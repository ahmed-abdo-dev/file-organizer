"""End-to-end tests for the command line."""

import io
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from organizer.cli import main


def touch(path: Path, content: str = "x") -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    return path


class CliTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)

    def run_cli(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = main([str(a) for a in args])
        return code, out.getvalue(), err.getvalue()

    def test_dry_run_changes_nothing(self):
        touch(self.root / "photo.jpg")
        code, out, _ = self.run_cli(self.root)
        self.assertEqual(code, 0)
        self.assertIn("Would move 1 file(s)", out)
        self.assertTrue((self.root / "photo.jpg").exists())

    def test_apply_then_undo(self):
        touch(self.root / "photo.jpg")
        code, out, _ = self.run_cli(self.root, "--apply")
        self.assertEqual(code, 0)
        self.assertIn("Moved 1 file(s)", out)
        self.assertTrue((self.root / "images" / "photo.jpg").exists())

        code, out, _ = self.run_cli(self.root, "--undo")
        self.assertEqual(code, 0)
        self.assertIn("Restored 1 file(s)", out)
        self.assertTrue((self.root / "photo.jpg").exists())

    def test_missing_folder(self):
        code, _, err = self.run_cli(self.root / "nope")
        self.assertEqual(code, 1)
        self.assertIn("not a folder", err)

    def test_undo_without_a_run(self):
        code, _, err = self.run_cli(self.root, "--undo")
        self.assertEqual(code, 1)
        self.assertIn("nothing to undo", err)

    def test_empty_folder(self):
        code, out, _ = self.run_cli(self.root)
        self.assertEqual(code, 0)
        self.assertIn("Nothing to do", out)
