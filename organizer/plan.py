"""Decide where each file should go, without moving anything yet.

Planning and moving are separate on purpose: a plan can be printed, checked by
a person, and tested without touching a single file.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Iterable

CATEGORIES: dict[str, tuple[str, ...]] = {
    "images": (".jpg", ".jpeg", ".png", ".gif", ".webp", ".heic", ".bmp", ".svg", ".tiff"),
    "documents": (".pdf", ".doc", ".docx", ".odt", ".rtf", ".txt", ".md", ".pages"),
    "spreadsheets": (".xls", ".xlsx", ".csv", ".ods", ".numbers"),
    "presentations": (".ppt", ".pptx", ".odp", ".key"),
    "audio": (".mp3", ".wav", ".m4a", ".aac", ".ogg", ".flac"),
    "video": (".mp4", ".mov", ".avi", ".mkv", ".webm", ".m4v"),
    "archives": (".zip", ".rar", ".7z", ".tar", ".gz"),
    "code": (".py", ".js", ".ts", ".html", ".css", ".json", ".sh", ".sql", ".ipynb"),
}

OTHER = "other"
MANIFEST_NAME = ".organizer-manifest.json"


def category_for(path: Path) -> str:
    suffix = path.suffix.lower()
    for category, suffixes in CATEGORIES.items():
        if suffix in suffixes:
            return category
    return OTHER


@dataclass(frozen=True)
class Move:
    source: Path
    target: Path


def _free_name(target: Path, taken: set[Path]) -> Path:
    """Never overwrite: report.pdf, report (2).pdf, report (3).pdf."""
    if target not in taken and not target.exists():
        return target
    stem, suffix, parent = target.stem, target.suffix, target.parent
    counter = 2
    while True:
        candidate = parent / f"{stem} ({counter}){suffix}"
        if candidate not in taken and not candidate.exists():
            return candidate
        counter += 1


def _date_folder(path: Path) -> str:
    moment = datetime.fromtimestamp(path.stat().st_mtime)
    return f"{moment.year:04d}/{moment.month:02d}"


def build_plan(
    root: str | Path,
    by: str = "type",
    include_hidden: bool = False,
) -> list[Move]:
    """Plan the moves for the files sitting directly inside `root`.

    Only top-level files are considered: folders are left alone, so running the
    tool twice cannot shuffle an already sorted folder.
    """
    root = Path(root)
    if not root.is_dir():
        raise NotADirectoryError(f"{root} is not a folder")
    if by not in {"type", "date"}:
        raise ValueError("by must be 'type' or 'date'")

    plan: list[Move] = []
    taken: set[Path] = set()
    for entry in sorted(root.iterdir()):
        if entry.name == MANIFEST_NAME:
            continue
        if entry.is_dir() or not entry.is_file():
            continue
        if entry.name.startswith(".") and not include_hidden:
            continue
        folder = category_for(entry) if by == "type" else _date_folder(entry)
        target = _free_name(root / folder / entry.name, taken)
        taken.add(target)
        plan.append(Move(source=entry, target=target))
    return plan


def describe(plan: Iterable[Move], root: str | Path, applied: bool) -> str:
    plan = list(plan)
    root = Path(root)
    if not plan:
        return f"Nothing to do in {root}."
    verb = "Moved" if applied else "Would move"
    lines = [f"{verb} {len(plan)} file(s) in {root}:"]
    for move in plan:
        lines.append(f"  {move.source.name}  ->  {move.target.relative_to(root)}")
    if not applied:
        lines.append("")
        lines.append("This was a dry run. Add --apply to actually move the files.")
    return "\n".join(lines)
