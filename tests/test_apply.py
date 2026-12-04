"""Tests for moving files and undoing it."""

import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from organizer.apply import apply_plan, undo
from organizer.plan import MANIFEST_NAME, build_plan


def touch(path: Path, content: str = "x") -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    return path


class ApplyTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)

    def test_files_are_moved_and_content_is_kept(self):
        touch(self.root / "photo.jpg", "image-bytes")
        touch(self.root / "invoice.pdf", "pdf-bytes")
        apply_plan(build_plan(self.root), self.root)
        self.assertFalse((self.root / "photo.jpg").exists())
        self.assertEqual((self.root / "images" / "photo.jpg").read_text(encoding="utf-8"), "image-bytes")
        self.assertEqual((self.root / "documents" / "invoice.pdf").read_text(encoding="utf-8"), "pdf-bytes")

    def test_manifest_records_the_moves(self):
        touch(self.root / "photo.jpg")
        manifest = apply_plan(build_plan(self.root), self.root)
        self.assertEqual(manifest.name, MANIFEST_NAME)
        payload = json.loads(manifest.read_text(encoding="utf-8"))
        self.assertEqual(payload["moves"], [{"from": "photo.jpg", "to": "images/photo.jpg"}])
        self.assertIn("created", payload)

    def test_undo_puts_files_back_and_removes_empty_folders(self):
        touch(self.root / "photo.jpg", "image-bytes")
        touch(self.root / "invoice.pdf")
        apply_plan(build_plan(self.root), self.root)
        restored = undo(self.root)
        self.assertEqual(sorted(restored), ["invoice.pdf", "photo.jpg"])
        self.assertEqual((self.root / "photo.jpg").read_text(encoding="utf-8"), "image-bytes")
        self.assertFalse((self.root / "images").exists())
        self.assertFalse((self.root / MANIFEST_NAME).exists())

    def test_undo_keeps_a_folder_that_still_has_files(self):
        touch(self.root / "photo.jpg")
        apply_plan(build_plan(self.root), self.root)
        touch(self.root / "images" / "later.jpg", "new")
        undo(self.root)
        self.assertTrue((self.root / "images" / "later.jpg").exists())

    def test_undo_without_manifest_is_an_error(self):
        with self.assertRaises(FileNotFoundError):
            undo(self.root)

    def test_running_twice_is_safe(self):
        touch(self.root / "photo.jpg")
        apply_plan(build_plan(self.root), self.root)
        self.assertEqual(build_plan(self.root), [])
