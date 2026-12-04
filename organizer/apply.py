"""Carry out a plan, and undo it later from the manifest it writes."""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Iterable

from .plan import MANIFEST_NAME, Move


def apply_plan(plan: Iterable[Move], root: str | Path) -> Path:
    """Move every file and write a manifest that can undo the run."""
    root = Path(root)
    plan = list(plan)
    done: list[dict[str, str]] = []
    for move in plan:
        move.target.parent.mkdir(parents=True, exist_ok=True)
        if move.target.exists():  # changed since the plan was made
            raise FileExistsError(f"{move.target} appeared while moving, stopping")
        move.source.rename(move.target)
        done.append({"from": str(move.source.relative_to(root)), "to": str(move.target.relative_to(root))})

    manifest = root / MANIFEST_NAME
    payload = {
        "created": datetime.now().isoformat(timespec="seconds"),
        "root": str(root),
        "moves": done,
    }
    manifest.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    return manifest


def undo(root: str | Path, manifest: str | Path | None = None) -> list[str]:
    """Put every file from the last run back, and remove the folders it created."""
    root = Path(root)
    manifest_path = Path(manifest) if manifest else root / MANIFEST_NAME
    if not manifest_path.exists():
        raise FileNotFoundError(f"no manifest at {manifest_path}, nothing to undo")

    payload = json.loads(manifest_path.read_text(encoding="utf-8"))
    restored: list[str] = []
    created_dirs: set[Path] = set()

    for entry in reversed(payload.get("moves", [])):
        source = root / entry["from"]
        target = root / entry["to"]
        if not target.exists():
            continue
        if source.exists():
            raise FileExistsError(f"{source} is occupied, stopping the undo")
        source.parent.mkdir(parents=True, exist_ok=True)
        target.rename(source)
        restored.append(str(source.relative_to(root)))
        parent = target.parent
        while parent != root and root in parent.parents:
            created_dirs.add(parent)
            parent = parent.parent

    for folder in sorted(created_dirs, key=lambda p: len(p.parts), reverse=True):
        try:
            folder.rmdir()  # only removes it when empty
        except OSError:
            pass

    manifest_path.unlink()
    return restored
