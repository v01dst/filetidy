import json
import os
import tempfile
import unittest
from pathlib import Path

from filetidy import apply_plan, classify, plan, undo
from filetidy.core import MANIFEST_NAME


class TestFiletidy(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.folder = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def touch(self, name, content=b"x"):
        p = self.folder / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(content)
        return p

    def test_classify_category(self):
        self.assertEqual(classify(self.touch("a.jpg"), "category"), "Images")
        self.assertEqual(classify(self.touch("b.pdf"), "category"), "Documents")
        self.assertEqual(classify(self.touch("c.unknown"), "category"), "Other")

    def test_classify_ext_and_size(self):
        f = self.touch("data.csv")
        self.assertEqual(classify(f, "ext"), "CSV")
        self.assertEqual(classify(f, "size"), "< 1 MB")

    def test_plan_skips_hidden_and_dirs(self):
        self.touch("photo.png")
        self.touch(".hidden_secret")
        self.touch("sub/nested.txt")
        moves = plan(self.folder)
        names = [src.name for src, _ in moves]
        self.assertEqual(names, ["photo.png"])

    def test_apply_and_undo(self):
        self.touch("photo.png")
        self.touch("notes.txt")
        moves = plan(self.folder)
        apply_plan(self.folder, moves, dry_run=True)
        self.assertTrue((self.folder / "photo.png").exists(), "dry run must not move")

        apply_plan(self.folder, moves, dry_run=False)
        self.assertTrue((self.folder / "Images" / "photo.png").exists())
        self.assertTrue((self.folder / "Documents" / "notes.txt").exists())
        self.assertTrue((self.folder / MANIFEST_NAME).exists())

        undo(self.folder)
        self.assertTrue((self.folder / "photo.png").exists())
        self.assertTrue((self.folder / "notes.txt").exists())
        self.assertFalse((self.folder / MANIFEST_NAME).exists())

    def test_conflict_gets_suffix(self):
        existing = self.touch("Images/photo.png", b"old")
        self.touch("photo.png", b"new")
        moves = plan(self.folder)
        performed = apply_plan(self.folder, moves, dry_run=False)
        dests = [str(d) for _, d in performed]
        self.assertTrue(any(d.endswith("photo_1.png") for d in dests))
        self.assertEqual(existing.read_bytes(), b"old")

    def test_bad_folder(self):
        with self.assertRaises(NotADirectoryError):
            plan(self.folder / "nope")

    def test_min_age_filter(self):
        self.touch("new.txt")
        old = self.touch("old.txt")
        os.utime(old, (1_600_000_000, 1_600_000_000))
        names = [src.name for src, _ in plan(self.folder, min_age=3600)]
        self.assertEqual(names, ["old.txt"])

    def test_undo_without_manifest(self):
        with self.assertRaises(FileNotFoundError):
            undo(self.folder)

    def test_manifest_is_valid_json(self):
        self.touch("song.mp3")
        apply_plan(self.folder, plan(self.folder), dry_run=False)
        data = json.loads((self.folder / MANIFEST_NAME).read_text(encoding="utf-8"))
        self.assertEqual(list(data.values()), ["song.mp3"])


if __name__ == "__main__":
    unittest.main()
