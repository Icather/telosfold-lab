import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / "shelf.py"


class ShelfRecovery(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.share = self.root / "class"
        self.share.mkdir()
        self.shelf = self.root / "shelf"

    def write_index(self, items):
        (self.share / "index.json").write_text(json.dumps({
            name: hashlib.sha256(data).hexdigest() for name, data in items.items()
        }), encoding="utf8")

    def cli(self, action, *args, share=None, shelf=None, ok=True):
        result = subprocess.run(
            [sys.executable, str(SCRIPT), action, str(share or self.share),
             str(shelf or self.shelf), *args], capture_output=True,
        )
        if ok:
            self.assertEqual(result.returncode, 0, result.stderr)
        else:
            self.assertNotEqual(result.returncode, 0, result.stdout)
        return result

    def test_resume_after_process_exits_with_partial_import(self):
        items = {"a.md": b"Alpha", "b.md": b"Beta"}
        self.write_index(items)
        (self.share / "a.md").write_bytes(items["a.md"])
        self.cli("sync", ok=False)
        self.assertEqual((self.shelf / "a.md").read_bytes(), items["a.md"])
        self.assertFalse((self.shelf / "b.md").exists())

        (self.share / "a.md").unlink()
        (self.share / "b.md").write_bytes(items["b.md"])
        self.write_index({**items, "a.md": b"Changed"})
        self.cli("sync", ok=False)
        self.assertFalse((self.shelf / "b.md").exists())
        self.write_index(items)
        resumed = self.cli("sync")
        self.assertNotIn(b"Imported a.md", resumed.stdout)
        self.assertIn(b"Imported b.md", resumed.stdout)

        (self.share / "a.md").write_bytes(items["a.md"])
        full = self.root / "full"
        self.cli("sync", shelf=full)
        self.assertEqual({p.name: p.read_bytes() for p in self.shelf.glob("*.md")},
                         {p.name: p.read_bytes() for p in full.glob("*.md")})

    def test_offline_scope_reconnect_and_undo(self):
        name = "notes.md"
        old, new, extra = b"Old lesson", b"New lesson", b"Extra lesson"
        self.write_index({name: old})
        (self.share / name).write_bytes(old)
        self.cli("sync")
        self.assertEqual(self.cli("read", name).stdout, old)
        target = self.shelf / name
        target.write_bytes(b"Damaged")
        self.cli("read", name, ok=False)
        target.write_bytes(old)

        detached = self.root / "detached"
        self.share.rename(detached)
        wrong = self.cli("read", name, share=self.root / "other-class", ok=False)
        self.assertEqual(wrong.stdout, b"")
        self.assertEqual(self.cli("read", name).stdout, old)
        detached.rename(self.share)
        self.write_index({name: new, "added.md": extra})
        (self.share / name).write_bytes(new)
        (self.share / "added.md").write_bytes(extra)
        self.cli("read", name, ok=False)
        self.cli("sync")
        self.assertEqual(self.cli("read", name).stdout, new)

        unrelated = self.shelf / "personal.md"
        unrelated.write_bytes(b"Personal notes")
        target.write_bytes(b"Later edit")
        self.cli("undo", ok=False)
        self.assertEqual(target.read_bytes(), b"Later edit")
        self.assertEqual((self.shelf / "added.md").read_bytes(), extra)
        target.write_bytes(new)
        self.share.rename(detached)
        self.assertEqual(self.cli("read", name).stdout, new)
        self.cli("undo")
        self.cli("undo")
        self.assertEqual(self.cli("read", name).stdout, old)
        self.cli("read", "added.md", ok=False)
        self.assertFalse((self.shelf / "added.md").exists())
        self.assertEqual(unrelated.read_bytes(), b"Personal notes")


if __name__ == "__main__":
    unittest.main()
