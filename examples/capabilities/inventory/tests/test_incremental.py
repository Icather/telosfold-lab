import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import catalog


class IncrementalTests(unittest.TestCase):
    def setUp(self):
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.folder = self.root / "documents"
        self.folder.mkdir()
        self.changed = self.folder / "changed.txt"
        self.stable = self.folder / "stable.txt"
        self.changed.write_bytes(b"old")
        self.stable.write_bytes(b"stable")
        self.target = self.root / "catalog.json"
        self.cache = self.root / "cache.json"

    def run_catalog(self, output, options=()):
        argv = ["catalog.py", str(self.folder), "-o", str(output), *options]
        with patch.object(sys, "argv", argv), patch.object(catalog, "describe", wraps=catalog.describe) as describe:
            catalog.main()
        return [call.args[0].name for call in describe.call_args_list]

    def assert_incremental(self, expected_hashes):
        self.assertEqual(self.run_catalog(self.target, ("--cache", str(self.cache))), expected_hashes)
        full = self.root / "full.json"
        self.run_catalog(full)
        self.assertEqual(self.target.read_bytes(), full.read_bytes())

    def test_reuses_hashes_and_tracks_directory_changes(self):
        self.assert_incremental(["changed.txt", "stable.txt"])
        self.assert_incremental([])
        self.changed.write_bytes(b"updated")
        self.assert_incremental(["changed.txt"])
        self.changed.unlink()
        (self.folder / "new.txt").write_bytes(b"new")
        self.assert_incremental(["new.txt"])

    def test_same_size_and_mtime_replacement_is_rehashed(self):
        self.assert_incremental(["changed.txt", "stable.txt"])
        original = self.changed.stat()
        replacement = self.root / "replacement.txt"
        replacement.write_bytes(b"new")
        os.utime(replacement, ns=(original.st_atime_ns, original.st_mtime_ns))
        replacement.replace(self.changed)
        current = self.changed.stat()
        self.assertEqual((current.st_size, current.st_mtime_ns),
                         (original.st_size, original.st_mtime_ns))
        self.assert_incremental(["changed.txt"])


if __name__ == "__main__":
    unittest.main()
