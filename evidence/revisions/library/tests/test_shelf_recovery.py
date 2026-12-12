import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / "shelf.py"


class ShelfRecovery(unittest.TestCase):
    def test_resume_read_offline_and_undo(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            share = root / "share"
            shelf = root / "shelf"
            share.mkdir()
            a, b = "a.md", "b.md"

            def publish(items):
                index = {name: hashlib.sha256(data).hexdigest() for name, data in items.items()}
                (share / "index.json").write_text(json.dumps(index), encoding="utf8")

            def cli(action, *args, local=shelf, check=True):
                return subprocess.run([sys.executable, str(SCRIPT), action, share, local, *args],
                                      capture_output=True, check=check)

            (share / a).write_bytes(b"old")
            publish({a: b"old"})
            cli("sync")
            self.assertEqual(cli("read", a).stdout, b"old")
            (shelf / a).write_bytes(b"damage")
            self.assertNotEqual(cli("read", a, check=False).returncode, 0)
            (shelf / a).write_bytes(b"old")

            updated = {a: b"new", b: b"second"}
            publish(updated)
            (share / a).write_bytes(updated[a])
            self.assertNotEqual(cli("sync", check=False).returncode, 0)
            self.assertEqual((shelf / a).read_bytes(), updated[a])
            self.assertFalse((shelf / b).exists())
            (share / b).write_bytes(updated[b])
            publish({a: b"old", b: updated[b]})
            self.assertNotEqual(cli("sync", check=False).returncode, 0)
            self.assertFalse((shelf / b).exists())
            publish(updated)
            (shelf / a).write_bytes(b"bad checkpoint")
            self.assertNotEqual(cli("sync", check=False).returncode, 0)
            self.assertFalse((shelf / b).exists())
            (shelf / a).write_bytes(updated[a])
            (share / a).unlink()
            cli("sync")
            (share / a).write_bytes(updated[a])
            reference = root / "reference"
            cli("sync", local=reference)
            for name in updated:
                self.assertEqual(cli("read", name).stdout, cli("read", name, local=reference).stdout)

            disconnected = root / "disconnected"
            share.rename(disconnected)
            self.assertEqual(cli("read", a).stdout, updated[a])
            (shelf / b).unlink()
            self.assertNotEqual(cli("read", b, check=False).returncode, 0)
            (shelf / b).write_bytes(b"later edit")
            self.assertNotEqual(cli("read", b, check=False).returncode, 0)
            independent = shelf / "independent.md"
            independent.write_bytes(b"keep me")
            self.assertNotEqual(cli("undo", check=False).returncode, 0)
            self.assertEqual((shelf / a).read_bytes(), updated[a])
            self.assertEqual((shelf / b).read_bytes(), b"later edit")
            (shelf / b).write_bytes(updated[b])
            cli("undo")
            cli("undo")
            self.assertEqual(cli("read", a).stdout, b"old")
            self.assertFalse((shelf / b).exists())
            self.assertEqual(independent.read_bytes(), b"keep me")

            disconnected.rename(share)
            self.assertNotEqual(cli("read", a, check=False).returncode, 0)
            cli("sync")
            self.assertEqual(cli("read", a).stdout, updated[a])


if __name__ == "__main__":
    unittest.main()
