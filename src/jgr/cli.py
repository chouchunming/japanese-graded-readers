from __future__ import annotations

import tempfile
from pathlib import Path
from typing import Annotated, Any, cast

import typer
from pydantic import ValidationError

from jgr.audio import MediaArtifactVersion, inspect_wav
from jgr.audition import (
    AUDITION_SPEEDS,
    AUDITION_TEXT,
    combine_audition_wavs,
    generate_audition_audio,
    render_audition_card,
    render_audition_video,
    write_card_sequence,
)
from jgr.curriculum import (
    CurriculumIssue,
    CurriculumReport,
    load_level_zero_curriculum,
    validate_level_zero_curriculum,
)
from jgr.curriculum_render import (
    CurriculumValidationError,
    build_curriculum_outputs,
    check_curriculum_outputs,
)
from jgr.export import export_book
from jgr.io import check_schemas, dump_stable_json, load_book, write_stable_json
from jgr.levels import load_level_profile
from jgr.manifest import sha256_file
from jgr.media_config import FontBundle, load_video_profile
from jgr.media_pipeline import build_book_media
from jgr.models import BuildManifest
from jgr.nemo import (
    DEFAULT_NEMO_BASE_URL,
    PINNED_NEMO_IMAGE,
    PINNED_NEMO_IMAGE_DIGEST,
    NemoClient,
    NemoError,
)
from jgr.text_render import render_scene_frame
from jgr.validation import ValidationReport, beginner_level_requires_romaji, validate_book
from jgr.youtube_bundle import (
    YouTubeVisibility,
    build_youtube_bundle,
)

DEFAULT_PROJECT_ROOT = Path(__file__).resolve().parents[2]

app = typer.Typer(help="Build and validate original Japanese graded readers.")
schema_app = typer.Typer(help="Manage generated JSON schemas.")
manifest_app = typer.Typer(help="Inspect build manifests.")
batch_app = typer.Typer(help="Validate or export a batch of books.")
nemo_app = typer.Typer(help="Inspect or use the pinned VOICEVOX Nemo engine.")
audio_app = typer.Typer(help="Build and inspect deterministic audiobook audio.")
render_app = typer.Typer(help="Render deterministic audiobook frames.")
media_app = typer.Typer(help="Build reproducible versioned book media.")
youtube_app = typer.Typer(help="Assemble verified YouTube upload bundles.")
curriculum_app = typer.Typer(help="Validate and generate the Level 0 curriculum.")
app.add_typer(schema_app, name="schema")
app.add_typer(manifest_app, name="manifest")
app.add_typer(batch_app, name="batch")
app.add_typer(nemo_app, name="nemo")
app.add_typer(audio_app, name="audio")
app.add_typer(render_app, name="render")
app.add_typer(media_app, name="media")
app.add_typer(youtube_app, name="youtube")
app.add_typer(curriculum_app, name="curriculum")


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
AuditionArtifactRootOption = Annotated[
    Path,
    typer.Option("--artifact-root", help="External durable root for generated audition media."),
]
RequiredArtifactRootOption = Annotated[
    Path,
    typer.Option("--artifact-root", help="External durable root for generated media."),
]
ArtifactVersionOption = Annotated[
    str,
    typer.Option(
        "--artifact-version",
        help="Immutable media artifact version (v4, v5, v6, v7, v8, or v9).",
    ),
]
OutputRootOption = Annotated[
    Path,
    typer.Option("--output-root", help="Local root for verified upload bundles."),
]
YouTubeArtifactVersionOption = Annotated[
    str,
    typer.Option("--artifact-version", help="Accepted artifact version (v7, v8, or v9)."),
]
YouTubeVisibilityOption = Annotated[
    str,
    typer.Option("--visibility", help="Upload visibility (public or unlisted)."),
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


def _curriculum_issue_payload(issue: CurriculumIssue) -> dict[str, Any]:
    return {
        "code": issue.code,
        "message": issue.message,
        "book_ids": list(issue.book_ids),
        "source": issue.source,
    }


def _curriculum_report_payload(report: CurriculumReport) -> dict[str, Any]:
    return {
        "valid": report.valid,
        "master_books": report.master_book_count,
        "detailed_books": report.detailed_book_count,
        "errors": [_curriculum_issue_payload(issue) for issue in report.errors],
        "warnings": [_curriculum_issue_payload(issue) for issue in report.warnings],
    }


def _book_paths(batch_dir: Path) -> list[Path]:
    return sorted(batch_dir.rglob("book.yaml"), key=lambda path: path.as_posix())


@youtube_app.command("bundle")
def youtube_bundle_command(
    book_dir: Path,
    artifact_root: RequiredArtifactRootOption,
    output_root: OutputRootOption,
    artifact_version: YouTubeArtifactVersionOption,
    visibility: YouTubeVisibilityOption,
    project_root: ProjectRootOption = DEFAULT_PROJECT_ROOT,
    json_output: JsonOption = False,
) -> None:
    if artifact_version not in {"v7", "v8", "v9"}:
        raise typer.BadParameter(
            "Only artifact versions v7, v8, and v9 are supported",
            param_hint="--artifact-version",
        )
    if visibility not in {"public", "unlisted"}:
        raise typer.BadParameter(
            "Only public and unlisted visibility are supported",
            param_hint="--visibility",
        )
    project_root = project_root.resolve(strict=True)
    artifact_root = artifact_root.resolve(strict=True)
    output_root = output_root.resolve(strict=False)
    if not book_dir.is_absolute():
        book_dir = project_root / book_dir
    book_dir = book_dir.resolve(strict=True)
    result = build_youtube_bundle(
        book_dir=book_dir,
        project_root=project_root,
        artifact_root=artifact_root,
        output_root=output_root,
        artifact_version=artifact_version,
        visibility=cast(YouTubeVisibility, visibility),
    )
    payload = {
        "book_id": result.book_id,
        "artifact_version": result.artifact_version,
        "visibility": result.visibility,
        "bundle_dir": str(result.bundle_dir),
        "files": [
            {"name": path.relative_to(result.bundle_dir).as_posix(), "sha256": sha256_file(path)}
            for path in result.files
        ],
    }
    _emit(
        payload,
        json_output=json_output,
        human=f"Assembled {result.book_id} {result.artifact_version}: {result.bundle_dir}",
    )


@media_app.command("build")
def media_build_command(
    book_dir: Path,
    artifact_root: RequiredArtifactRootOption,
    artifact_version: ArtifactVersionOption = "v4",
    base_url: NemoBaseUrlOption = DEFAULT_NEMO_BASE_URL,
    project_root: ProjectRootOption = DEFAULT_PROJECT_ROOT,
    json_output: JsonOption = False,
) -> None:
    if artifact_version not in {"v4", "v5", "v6", "v7", "v8", "v9"}:
        raise typer.BadParameter(
            "Only artifact versions v4, v5, v6, v7, v8, and v9 are supported",
            param_hint="--artifact-version",
        )
    project_root = project_root.resolve(strict=True)
    if not book_dir.is_absolute():
        book_dir = project_root / book_dir
    book_dir = book_dir.resolve(strict=True)
    with NemoClient.create(base_url) as nemo_client:
        result = build_book_media(
            book_dir=book_dir,
            project_root=project_root,
            artifact_root=artifact_root,
            artifact_version=cast(MediaArtifactVersion, artifact_version),
            nemo_client=nemo_client,
        )
    manifest_path = book_dir / f"manifest-{result.artifact_version}.json"
    payload = {
        "book_id": result.book_id,
        "artifact_version": result.artifact_version,
        "preview_path": result.preview_path.relative_to(artifact_root).as_posix(),
        "final_path": result.final_path.relative_to(artifact_root).as_posix(),
        "thumbnail_path": result.thumbnail_path.relative_to(artifact_root).as_posix(),
        "ja_subtitle_path": result.ja_subtitle_path.relative_to(project_root).as_posix(),
        "zh_tw_subtitle_path": result.zh_tw_subtitle_path.relative_to(project_root).as_posix(),
        "manifest_path": manifest_path.relative_to(project_root).as_posix(),
        "sha256": {
            "preview": sha256_file(result.preview_path),
            "final": sha256_file(result.final_path),
            "thumbnail": sha256_file(result.thumbnail_path),
            "ja_subtitle": sha256_file(result.ja_subtitle_path),
            "zh_tw_subtitle": sha256_file(result.zh_tw_subtitle_path),
            "manifest": sha256_file(manifest_path),
        },
        "duration_seconds": result.qa_report.media.duration_seconds,
        "qa_passed": result.qa_report.passed,
    }
    _emit(
        payload,
        json_output=json_output,
        human=f"Built {result.book_id} {result.artifact_version}: {result.final_path}",
    )


@audio_app.command("inspect")
def audio_inspect_command(
    path: Path,
    json_output: JsonOption = False,
) -> None:
    report = inspect_wav(path)
    payload = {
        "path": str(report.path),
        "sha256": report.sha256,
        "channels": report.channels,
        "sample_width_bytes": report.sample_width_bytes,
        "sample_rate": report.sample_rate,
        "frame_count": report.frame_count,
        "duration_seconds": report.duration_seconds,
        "silence_ratio": report.silence_ratio,
        "peak_ratio": report.peak_ratio,
        "clipped": report.clipped,
    }
    _emit(
        payload,
        json_output=json_output,
        human=f"{path}: {report.duration_seconds:.3f}s, peak={report.peak_ratio:.4f}",
    )


@render_app.command("scene")
def render_scene_command(
    book_dir: Path,
    scene_id: str,
    active_line_id: str,
    artifact_root: RequiredArtifactRootOption,
    project_root: ProjectRootOption = DEFAULT_PROJECT_ROOT,
    json_output: JsonOption = False,
) -> None:
    book = load_book(book_dir / "book.yaml")
    scene = next((candidate for candidate in book.scenes if candidate.id == scene_id), None)
    if scene is None:
        raise typer.BadParameter(f"Unknown scene: {scene_id}")
    output_path = artifact_root / "video" / book.id / "frames" / f"{active_line_id}.png"
    rendered = render_scene_frame(
        scene,
        active_line_id=active_line_id,
        illustration_path=artifact_root / scene.image,
        output_path=output_path,
        font_bundle=FontBundle.from_project_root(project_root),
        profile=load_video_profile(project_root / "config" / "video.yaml"),
        show_romaji=beginner_level_requires_romaji(book.level),
        picture_first=book.level.casefold() in {"start", "1a", "1b", "1c", "1d"},
    )
    payload = {
        "book_id": book.id,
        "scene_id": scene.id,
        "line_id": active_line_id,
        "path": rendered.path.relative_to(artifact_root).as_posix(),
        "sha256": rendered.sha256,
        "text_bounds": rendered.text_bounds,
    }
    _emit(
        payload,
        json_output=json_output,
        human=f"Rendered {rendered.path}",
    )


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


@curriculum_app.command("validate")
def curriculum_validate_command(
    project_root: ProjectRootOption = DEFAULT_PROJECT_ROOT,
    json_output: JsonOption = False,
) -> None:
    project_root = project_root.resolve(strict=True)
    corpus = load_level_zero_curriculum(project_root / "curriculum/level-0")
    report = validate_level_zero_curriculum(corpus, project_root=project_root)
    _emit(
        _curriculum_report_payload(report),
        json_output=json_output,
        human=(
            f"{'VALID' if report.valid else 'INVALID'}: "
            f"{report.master_book_count} master books, "
            f"{report.detailed_book_count} detailed books"
        ),
    )
    if not report.valid:
        raise typer.Exit(code=1)


@curriculum_app.command("generate")
def curriculum_generate_command(
    project_root: ProjectRootOption = DEFAULT_PROJECT_ROOT,
    check: Annotated[
        bool,
        typer.Option("--check", help="Check generated curriculum drift without writing."),
    ] = False,
    json_output: JsonOption = False,
) -> None:
    project_root = project_root.resolve(strict=True)
    try:
        result = (
            check_curriculum_outputs(project_root)
            if check
            else build_curriculum_outputs(project_root)
        )
    except CurriculumValidationError as error:
        payload = _curriculum_report_payload(error.report)
        payload["current"] = False
        payload["paths"] = []
        _emit(
            payload,
            json_output=json_output,
            human="Curriculum is invalid; generated outputs were not changed",
        )
        raise typer.Exit(code=1) from None
    paths = [path.relative_to(project_root).as_posix() for path in result.paths]
    payload = {
        **_curriculum_report_payload(result.report),
        "current": result.current,
        "paths": paths,
    }
    _emit(
        payload,
        json_output=json_output,
        human=(
            f"Curriculum outputs are {'current' if result.current else 'drifted'}: "
            + ", ".join(paths)
        ),
    )
    if not result.current:
        raise typer.Exit(code=1)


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


@nemo_app.command("audition")
def nemo_audition_command(
    artifact_root: AuditionArtifactRootOption,
    base_url: NemoBaseUrlOption = DEFAULT_NEMO_BASE_URL,
    project_root: ProjectRootOption = DEFAULT_PROJECT_ROOT,
    json_output: JsonOption = False,
) -> None:
    audio_dir = artifact_root / "audio" / "audition"
    cards_dir = audio_dir / "cards"
    combined_wav = audio_dir / "audition-combined.wav"
    card_sequence = audio_dir / "cards.ffconcat"
    video_path = artifact_root / "video" / "audition-nemo-cast.mp4"
    metadata_path = audio_dir / "audition-metadata.json"

    try:
        font_bundle = FontBundle.from_project_root(project_root)
        with NemoClient.create(base_url) as client:
            engine_version = client.engine_version()
            if engine_version != "0.26.0":
                raise ValueError(f"Expected VOICEVOX Nemo 0.26.0, received {engine_version}")
            speakers = client.speakers()
            artifacts = generate_audition_audio(client, speakers, audio_dir)

        cards = tuple(
            render_audition_card(
                artifact.variant,
                cards_dir / f"{artifact.variant.sequence:02}.png",
                font_bundle,
                total_variants=len(artifacts),
            )
            for artifact in artifacts
        )
        durations = combine_audition_wavs(artifacts, audio_dir, combined_wav)
        write_card_sequence(cards, durations, card_sequence)
        render_audition_video(
            card_sequence,
            combined_wav,
            video_path,
            duration_seconds=sum(durations),
        )
    except (NemoError, OSError, ValueError, RuntimeError) as error:
        _emit(
            {"base_url": base_url, "error": str(error), "generated": False},
            json_output=json_output,
            human=f"Audition generation failed: {error}",
        )
        raise typer.Exit(code=1) from None

    combined_wav_sha256 = sha256_file(combined_wav)
    video_sha256 = sha256_file(video_path)
    metadata = {
        "schema_version": 1,
        "engine_version": engine_version,
        "image": PINNED_NEMO_IMAGE,
        "image_digest": PINNED_NEMO_IMAGE_DIGEST,
        "credit": "VOICEVOX Nemo",
        "audition_text": AUDITION_TEXT,
        "speed_variants": [
            {"name": name, "speed_scale": speed_scale} for name, speed_scale in AUDITION_SPEEDS
        ],
        "speakers": [speaker.model_dump(mode="json") for speaker in speakers],
        "artifacts": [artifact.model_dump(mode="json") for artifact in artifacts],
        "combined_wav": {
            "path": "audio/audition/audition-combined.wav",
            "sha256": combined_wav_sha256,
            "duration_seconds": sum(durations),
        },
        "video": {
            "path": "video/audition-nemo-cast.mp4",
            "sha256": video_sha256,
        },
    }
    write_stable_json(metadata_path, metadata)
    payload = {
        "engine_version": engine_version,
        "speaker_count": len(speakers),
        "wav_count": len(artifacts),
        "metadata": metadata_path.relative_to(artifact_root).as_posix(),
        "video": video_path.relative_to(artifact_root).as_posix(),
        "video_sha256": video_sha256,
    }
    _emit(
        payload,
        json_output=json_output,
        human=f"Generated {len(artifacts)} audition WAVs and {video_path}",
    )


if __name__ == "__main__":
    app()
