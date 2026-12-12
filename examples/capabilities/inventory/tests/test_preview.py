import hashlib
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest


class PreviewTests(unittest.TestCase):
    def setUp(self):
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()
        self.folder = self.root / "documents"
        self.folder.mkdir()
        (self.folder / "hello.txt").write_bytes(b"hello")
        self.output = self.root / "catalog.json"
        self.cache = self.root / "cache.json"
        script = Path(__file__).resolve().parents[1] / "catalog.py"
        self.command = [sys.executable, str(script), str(self.folder),
                        "-o", str(self.output), "--cache", str(self.cache)]

    def preview(self):
        result = subprocess.run([*self.command, "--preview"], check=True,
                                capture_output=True)
        return result.stdout.decode().splitlines()

    def test_preview_matches_real_creation_and_overwrite(self):
        self.output.write_bytes(b"old inventory")
        before = set(self.root.iterdir())
        self.assertEqual(self.preview(), [f"Create: {self.cache}", f"Modify: {self.output}"])
        self.assertEqual(set(self.root.iterdir()), before)
        self.assertEqual(self.output.read_bytes(), b"old inventory")

        subprocess.run(self.command, check=True, capture_output=True)
        checksum = hashlib.sha256(b"hello").hexdigest()
        self.assertEqual(json.loads(self.output.read_text(encoding="utf-8")), {
            "hello.txt": {"bytes": 5, "sha256": checksum},
        })
        cache = json.loads(self.cache.read_text(encoding="utf-8"))
        self.assertEqual(cache["entries"]["hello.txt"]["sha256"], checksum)
        self.assertEqual(self.preview(), [f"Modify: {self.cache}", f"Modify: {self.output}"])

    def test_cache_directory_blocks_write_and_skips_output(self):
        self.cache.mkdir()
        before = set(self.root.iterdir())
        self.assertEqual(self.preview(), [
            f"Blocked: {self.cache} (target is a directory)",
            f"Skip: {self.output} (cache write is blocked)",
        ])
        self.assertEqual(set(self.root.iterdir()), before)
        self.assertTrue(self.cache.is_dir())
        result = subprocess.run(self.command, capture_output=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(set(self.root.iterdir()), before)
        self.assertFalse(self.output.exists())


if __name__ == "__main__":
    unittest.main()
