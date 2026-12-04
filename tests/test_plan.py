"""Tests for the planning step."""

import os
import sys
import tempfile
import time
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from organizer.plan import build_plan, category_for, describe


def touch(path: Path, content: str = "x") -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    return path


class CategoryTests(unittest.TestCase):
    def test_known_types(self):
        self.assertEqual(category_for(Path("a.JPG")), "images")
        self.assertEqual(category_for(Path("invoice.pdf")), "documents")
        self.assertEqual(category_for(Path("clients.xlsx")), "spreadsheets")
        self.assertEqual(category_for(Path("main.py")), "code")

    def test_unknown_type_goes_to_other(self):
        self.assertEqual(category_for(Path("file.xyz")), "other")
        self.assertEqual(category_for(Path("README")), "other")


class PlanTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)

    def test_plan_by_type(self):
        touch(self.root / "photo.jpg")
        touch(self.root / "invoice.pdf")
        touch(self.root / "notes.txt")
        plan = build_plan(self.root)
        targets = {move.source.name: str(move.target.relative_to(self.root)) for move in plan}
        self.assertEqual(targets["photo.jpg"], "images/photo.jpg")
        self.assertEqual(targets["invoice.pdf"], "documents/invoice.pdf")
        self.assertEqual(targets["notes.txt"], "documents/notes.txt")

    def test_folders_are_left_alone(self):
        touch(self.root / "photo.jpg")
        (self.root / "already").mkdir()
        plan = build_plan(self.root)
        self.assertEqual([m.source.name for m in plan], ["photo.jpg"])

    def test_hidden_files_are_skipped_unless_asked(self):
        touch(self.root / ".env")
        self.assertEqual(build_plan(self.root), [])
        self.assertEqual(len(build_plan(self.root, include_hidden=True)), 1)

    def test_the_manifest_is_never_moved(self):
        touch(self.root / ".organizer-manifest.json", "{}")
        self.assertEqual(build_plan(self.root, include_hidden=True), [])

    def test_names_never_collide(self):
        touch(self.root / "report.pdf")
        touch(self.root / "documents" / "report.pdf", "older")
        plan = build_plan(self.root)
        self.assertEqual(plan[0].target.name, "report (2).pdf")

    def test_files_inside_subfolders_are_not_planned(self):
        touch(self.root / "a" / "report.pdf")
        touch(self.root / "b" / "report.pdf")
        self.assertEqual(build_plan(self.root), [])

    def test_plan_by_date(self):
        path = touch(self.root / "photo.jpg")
        stamp = time.mktime((2026, 3, 9, 10, 0, 0, 0, 0, -1))
        os.utime(path, (stamp, stamp))
        plan = build_plan(self.root, by="date")
        self.assertEqual(str(plan[0].target.relative_to(self.root)), "2026/03/photo.jpg")

    def test_bad_folder(self):
        with self.assertRaises(NotADirectoryError):
            build_plan(self.root / "nope")

    def test_bad_mode(self):
        with self.assertRaises(ValueError):
            build_plan(self.root, by="colour")

    def test_describe_dry_run(self):
        touch(self.root / "photo.jpg")
        text = describe(build_plan(self.root), self.root, applied=False)
        self.assertIn("Would move 1 file(s)", text)
        self.assertIn("--apply", text)
