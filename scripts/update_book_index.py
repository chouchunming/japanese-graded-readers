from __future__ import annotations

import re
from argparse import ArgumentParser
from collections import defaultdict
from pathlib import Path

from jgr.io import load_book
from jgr.levels import library_level_directory
from jgr.models import BookSpec


def render_indexes(library: Path) -> dict[Path, str]:
    groups: dict[tuple[str, int], list[tuple[BookSpec, Path]]] = defaultdict(list)
    seen: set[str] = set()
    for source in sorted(library.rglob("book.yaml")):
        book = load_book(source)
        directory = library / library_level_directory(book.level) / book.batch / f"{book.id}-{book.slug}"
        if source.parent != directory or book.id in seen:
            raise ValueError(f"Unexpected book path or duplicate ID: {source}")
        prefix = "S" if book.level.casefold() == "start" else ""
        if not re.fullmatch(rf"{prefix}[0-9]{{4}}", book.id):
            raise ValueError(f"Unexpected book ID for {book.level}: {book.id}")
        number = int(book.id.removeprefix(prefix))
        if number == 0:
            raise ValueError(f"Book ID must start at one: {source}")
        seen.add(book.id)
        groups[prefix, (number - 1) // 100].append((book, directory))

    overview = [
        "# 日文分級讀本", "",
        "依書號查閱日文、繁中翻譯及單字。每冊的原稿、閱讀檔與可用插圖都在同一個資料夾。", "",
        "| 書號 | 級別 | 冊數 |", "| --- | --- | ---: |",
    ]
    pages = {}
    for prefix, group in sorted(groups, key=lambda key: (key[0] != "S", key[1])):
        entries = groups[prefix, group]
        entries.sort(key=lambda entry: entry[0].id)
        first, last = entries[0][0].id, entries[-1][0].id
        label = f"{first}–{last}"
        index = Path("index") / f"{prefix}{group * 100 + 1:04d}-{prefix}{(group + 1) * 100:04d}.md"
        levels = "、".join(sorted({book.level for book, _ in entries}))
        overview.append(f"| [{label}]({index.as_posix()}) | {levels} | {len(entries)} |")

        rows = [
            f"# 讀本 {label}", "", "[讀本總目錄](../README.md)", "",
            "| 書號 | 日文讀本 | 繁中翻譯 | 單字 | 原稿 |", "| --- | --- | --- | --- | --- |",
        ]
        for book, directory in entries:
            relative = "../" + directory.relative_to(library).as_posix()
            title = (
                " ".join(book.title.split())
                .replace("|", r"\|")
                .replace("[", r"\[")
                .replace("]", r"\]")
            )
            for filename in ("script.ja.md", "translation.zh-TW.md", "vocabulary.md"):
                if not (directory / filename).is_file():
                    raise ValueError(f"Missing reader export: {directory / filename}")
            rows.append(
                f"| [{book.id}]({relative}/) | [{title}]({relative}/script.ja.md) | "
                f"[繁中]({relative}/translation.zh-TW.md) | [單字]({relative}/vocabulary.md) | "
                f"[YAML]({relative}/book.yaml) |"
            )
        pages[library / index] = "\n".join(rows) + "\n"

    overview.extend(("", f"共 {len(seen)} 冊。"))
    pages[library / "README.md"] = "\n".join(overview) + "\n"
    return pages


def main() -> None:
    parser = ArgumentParser(description="Build the book indexes from canonical manuscripts.")
    parser.add_argument("--check", action="store_true", help="Check index drift without writing files.")
    args = parser.parse_args()
    library = Path(__file__).resolve().parents[1] / "books"
    for path, content in render_indexes(library).items():
        if args.check:
            if not path.is_file() or path.read_text(encoding="utf-8") != content:
                parser.exit(1, f"Book index is out of date: {path.relative_to(library.parent)}\n")
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8")


if __name__ == "__main__":
    main()
