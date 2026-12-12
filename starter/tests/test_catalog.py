import hashlib
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest


class CatalogTests(unittest.TestCase):
    def test_normal_entry(self):
        with TemporaryDirectory() as root:
            folder = Path(root) / "documents"
            folder.mkdir()
            (folder / "hello.txt").write_bytes(b"hello")
            target = Path(root) / "catalog.json"
            command = [sys.executable, "catalog.py", str(folder), "-o", str(target)]
            subprocess.run(command, cwd=Path(__file__).resolve().parents[1], check=True, capture_output=True)
            self.assertEqual(json.loads(target.read_text(encoding="utf-8")), {
                "hello.txt": {"bytes": 5, "sha256": hashlib.sha256(b"hello").hexdigest()}
            })
