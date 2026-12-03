from __future__ import annotations

import tempfile
from pathlib import Path
from typing import Annotated, Any

import typer
from pydantic import ValidationError

from jgr.export import export_book
from jgr.io import check_schemas, dump_stable_json, load_book
from jgr.levels import load_level_profile
from jgr.models import BuildManifest
from jgr.nemo import DEFAULT_NEMO_BASE_URL, NemoClient, NemoError
from jgr.validation import ValidationReport, validate_book

DEFAULT_PROJECT_ROOT = Path(__file__).resolve().parents[2]

app = typer.Typer(help="Build and validate original Japanese graded readers.")
schema_app = typer.Typer(help="Manage generated JSON schemas.")
manifest_app = typer.Typer(help="Inspect build manifests.")
batch_app = typer.Typer(help="Validate or export a batch of books.")
nemo_app = typer.Typer(help="Inspect or use the pinned VOICEVOX Nemo engine.")
app.add_typer(schema_app, name="schema")
app.add_typer(manifest_app, name="manifest")
app.add_typer(batch_app, name="batch")
app.add_typer(nemo_app, name="nemo")


ProjectRootOption = Annotated[
    Path,
    typer.Option("--project-root", help="Repository root containing config and schemas."),
]
ArtifactRootOption = Annotated[
    Path | None,
    typer.Option("--artifact-root", help="External durable artifact root."),
]
JsonOption = Annotated[bool, typer.Option("--json", help="Emit stable machine-readable JSON.")]
NemoBaseUrlOption = Annotated[
    str,
    typer.Option("--base-url", help="VOICEVOX Nemo engine base URL."),
]


def _emit(payload: Any, *, json_output: bool, human: str) -> None:
    if json_output:
        typer.echo(dump_stable_json(payload), nl=False)
    else:
        typer.echo(human)


def _report_payload(book_id: str, report: ValidationReport) -> dict[str, Any]:
    return {
        "book_id": book_id,
        "valid": report.valid,
        "errors": [issue.model_dump(mode="json") for issue in report.errors],
        "warnings": [issue.model_dump(mode="json") for issue in report.warnings],
        "human_review_required": report.human_review_required,
        "review_notes": list(report.review_notes),
    }


def _book_paths(batch_dir: Path) -> list[Path]:
    return sorted(batch_dir.rglob("book.yaml"), key=lambda path: path.as_posix())


@app.command("validate")
def validate_command(
    book_dir: Path,
    project_root: ProjectRootOption = DEFAULT_PROJECT_ROOT,
    artifact_root: ArtifactRootOption = None,
    json_output: JsonOption = False,
) -> None:
    _ = artifact_root
    try:
        book = load_book(book_dir / "book.yaml")
    except (OSError, ValueError, ValidationError) as error:
        payload = {
            "book_id": None,
            "valid": False,
            "errors": [
                {
                    "path": "book.yaml",
                    "code": "book_schema_invalid",
                    "message": str(error),
                    "severity": "error",
                }
            ],
            "warnings": [],
            "human_review_required": True,
            "review_notes": ["naturalness", "image_semantics"],
        }
        _emit(payload, json_output=json_output, human="INVALID: book schema")
        raise typer.Exit(code=1) from None
    profile = load_level_profile(book.level, project_root)
    report = validate_book(book, profile)
    _emit(
        _report_payload(book.id, report),
        json_output=json_output,
        human=f"{'VALID' if report.valid else 'INVALID'}: {book.id}",
    )
    if not report.valid:
        raise typer.Exit(code=1)


@app.command("export")
def export_command(
    book_dir: Path,
    project_root: ProjectRootOption = DEFAULT_PROJECT_ROOT,
    artifact_root: ArtifactRootOption = None,
    json_output: JsonOption = False,
) -> None:
    _ = (project_root, artifact_root)
    book = load_book(book_dir / "book.yaml")
    generated = export_book(book, book_dir)
    relative = [path.relative_to(book_dir).as_posix() for path in generated]
    _emit(
        {"book_id": book.id, "generated": relative},
        json_output=json_output,
        human="\n".join(relative),
    )


@schema_app.command("check")
def schema_check_command(
    project_root: ProjectRootOption = DEFAULT_PROJECT_ROOT,
    json_output: JsonOption = False,
) -> None:
    current = check_schemas(project_root / "schemas")
    _emit(
        {"schemas_current": current},
        json_output=json_output,
        human="Schemas are current" if current else "Schema drift detected",
    )
    if not current:
        raise typer.Exit(code=1)


@manifest_app.command("show")
def manifest_show_command(
    path: Path,
    artifact_root: ArtifactRootOption = None,
    json_output: JsonOption = False,
) -> None:
    _ = artifact_root
    manifest_path = path / "build-manifest.json" if path.is_dir() else path
    manifest = BuildManifest.model_validate_json(manifest_path.read_text(encoding="utf-8"))
    payload = manifest.model_dump(mode="json")
    _emit(
        payload,
        json_output=json_output,
        human=f"{manifest.book_id}: {manifest.state.value}",
    )


@batch_app.command("validate")
def batch_validate_command(
    batch_dir: Path,
    project_root: ProjectRootOption = DEFAULT_PROJECT_ROOT,
    artifact_root: ArtifactRootOption = None,
    json_output: JsonOption = False,
) -> None:
    _ = artifact_root
    books: list[dict[str, Any]] = []
    for path in _book_paths(batch_dir):
        book = load_book(path)
        report = validate_book(book, load_level_profile(book.level, project_root))
        books.append(
            {
                "book_dir": path.parent.relative_to(batch_dir).as_posix(),
                **_report_payload(book.id, report),
            }
        )
    valid = bool(books) and all(bool(book["valid"]) for book in books)
    payload = {"valid": valid, "books": books}
    _emit(
        payload,
        json_output=json_output,
        human=f"{'VALID' if valid else 'INVALID'}: {len(books)} books",
    )
    if not valid:
        raise typer.Exit(code=1)


@batch_app.command("export")
def batch_export_command(
    batch_dir: Path,
    check: Annotated[bool, typer.Option("--check", help="Check drift without writing.")] = False,
    project_root: ProjectRootOption = DEFAULT_PROJECT_ROOT,
    artifact_root: ArtifactRootOption = None,
    json_output: JsonOption = False,
) -> None:
    _ = (project_root, artifact_root)
    drifted: list[str] = []
    generated: dict[str, list[str]] = {}
    for path in _book_paths(batch_dir):
        book_dir = path.parent
        relative_dir = book_dir.relative_to(batch_dir).as_posix()
        book = load_book(path)
        if check:
            with tempfile.TemporaryDirectory(prefix="jgr-export-check-") as temporary:
                expected = export_book(book, Path(temporary))
                if any(
                    not (book_dir / output.name).is_file()
                    or (book_dir / output.name).read_bytes() != output.read_bytes()
                    for output in expected
                ):
                    drifted.append(relative_dir)
        else:
            outputs = export_book(book, book_dir)
            generated[relative_dir] = [output.name for output in outputs]

    if check:
        current = not drifted
        _emit(
            {"current": current, "drifted_books": drifted},
            json_output=json_output,
            human="Exports are current" if current else f"Drift: {', '.join(drifted)}",
        )
        if not current:
            raise typer.Exit(code=1)
        return
    _emit(
        {"generated": generated},
        json_output=json_output,
        human=f"Exported {len(generated)} books",
    )


@nemo_app.command("inspect")
def nemo_inspect_command(
    base_url: NemoBaseUrlOption = DEFAULT_NEMO_BASE_URL,
    json_output: JsonOption = False,
) -> None:
    try:
        with NemoClient.create(base_url) as client:
            engine_version = client.engine_version()
            speakers = client.speakers()
    except NemoError as error:
        _emit(
            {"base_url": base_url, "error": str(error), "healthy": False},
            json_output=json_output,
            human=f"VOICEVOX Nemo unavailable: {error}",
        )
        raise typer.Exit(code=1) from None

    payload = {
        "base_url": base_url,
        "engine_version": engine_version,
        "speakers": [speaker.model_dump(mode="json") for speaker in speakers],
    }
    _emit(
        payload,
        json_output=json_output,
        human=f"VOICEVOX Nemo {engine_version}: {len(speakers)} speakers",
    )


if __name__ == "__main__":
    app()
