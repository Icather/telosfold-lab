from pathlib import Path
import hashlib
import json
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / "shelf.py"


class Shelf(unittest.TestCase):
    def test_read_imported_lesson_and_reject_damage(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "class"
            local = Path(tmp) / "shelf"
            source.mkdir()
            data = b"One lesson"
            name = "notes.md"
            (source / name).write_bytes(data)
            (source / "index.json").write_text(json.dumps({name: hashlib.sha256(data).hexdigest()}))
            cmd = [sys.executable, str(SCRIPT)]
            subprocess.run([*cmd, "sync", source, local], capture_output=True, check=True)
            read = [*cmd, "read", source, local, name]
            self.assertEqual(subprocess.check_output(read), data)
            (local / name).write_bytes(b"damaged")
            self.assertNotEqual(subprocess.run(read, capture_output=True).returncode, 0)
