import hashlib
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest


class DeduplicationTests(unittest.TestCase):
    def setUp(self):
        root = Path(self.enter_temp_directory())
        self.folder = root / "input"
        self.folder.mkdir()
        self.target = root / "catalog.json"
        self.contents = {
            "z/copy.bin": b"shared-prefix-a",
            "similar.bin": b"shared-prefix-b",
            "a/original.dat": b"shared-prefix-a",
            "empty-two": b"",
            "empty-one": b"",
            "single.txt": b"one file",
        }
        for name, content in self.contents.items():
            path = self.folder / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(content)

    def enter_temp_directory(self):
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        return temporary.name

    def run_catalog(self, *options):
        script = Path(__file__).resolve().parents[1] / "catalog.py"
        result = subprocess.run(
            [sys.executable, str(script), str(self.folder), "-o", str(self.target), *options],
            capture_output=True, text=True,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(self.target.read_text(encoding="utf-8"))

    def expected_inventory(self):
        return {
            name: {"bytes": len(content), "sha256": hashlib.sha256(content).hexdigest()}
            for name, content in self.contents.items()
        }

    def test_default_keeps_all_paths(self):
        self.assertEqual(self.run_catalog(), self.expected_inventory())

    def test_groups_by_full_content_and_rescans_changed_files(self):
        expected = self.expected_inventory()
        del expected["z/copy.bin"]
        del expected["empty-two"]
        expected["a/original.dat"]["duplicates"] = ["z/copy.bin"]
        expected["empty-one"]["duplicates"] = ["empty-two"]

        self.assertEqual(self.run_catalog("--deduplicate"), expected)
        first_output = self.target.read_bytes()
        self.assertEqual(self.run_catalog("--deduplicate"), expected)
        self.assertEqual(self.target.read_bytes(), first_output)
        for name, content in self.contents.items():
            self.assertEqual((self.folder / name).read_bytes(), content)
        self.assertEqual(self.run_catalog(), self.expected_inventory())

        self.contents["z/copy.bin"] = b"shared-prefix-c"
        (self.folder / "z/copy.bin").write_bytes(self.contents["z/copy.bin"])
        expected = self.expected_inventory()
        del expected["empty-two"]
        expected["empty-one"]["duplicates"] = ["empty-two"]
        self.assertEqual(self.run_catalog("--deduplicate"), expected)


if __name__ == "__main__":
    unittest.main()
