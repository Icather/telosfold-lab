import hashlib
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest


class SuffixFilterTests(unittest.TestCase):
    def test_multiple_suffixes_match_only_the_final_suffix(self):
        with TemporaryDirectory() as root:
            folder = Path(root) / "documents"
            (folder / "nested").mkdir(parents=True)
            (folder / "report.TXT").write_bytes(b"report")
            (folder / "nested" / "notes.md").write_bytes(b"notes")
            (folder / "report.txt.bak").write_bytes(b"backup")
            (folder / "README").write_bytes(b"readme")
            target = Path(root) / "catalog.json"
            command = [sys.executable, "catalog.py", str(folder), "-o", str(target),
                       "--suffix", "txt", ".MD"]
            subprocess.run(command, cwd=Path(__file__).resolve().parents[1],
                           check=True, capture_output=True)
            self.assertEqual(json.loads(target.read_text(encoding="utf-8")), {
                "report.TXT": {"bytes": 6, "sha256": hashlib.sha256(b"report").hexdigest()},
                "nested/notes.md": {"bytes": 5, "sha256": hashlib.sha256(b"notes").hexdigest()},
            })


if __name__ == "__main__":
    unittest.main()
