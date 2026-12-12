"""Apply one independent acceptance rule to two outputs of the Preview protocol."""
from hashlib import sha256
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
BUILDER = ROOT / "build_kit.py"
CATALOG = ROOT / "examples/capabilities/inventory/catalog.py"


def state(root):
    return {p.relative_to(root): (sha256(p.read_bytes()).hexdigest(), p.stat().st_mtime_ns)
            if p.is_file() else None for p in root.rglob("*")}


class PreviewAcceptance(unittest.TestCase):
    def test_published_preview_original(self):
        original = (ROOT / "docs/protocol/preview.zh-CN.md").read_bytes()
        self.assertIn(sha256(original).hexdigest(), (ROOT / "TRIALS.md").read_text(encoding="utf8"))

    def operation(self, command, preview=False):
        args = [sys.executable, "-B", "-X", "utf8", *command]
        if preview:
            args.append("--preview")
        return subprocess.run(args, text=True, encoding="utf8", capture_output=True, timeout=15, check=True).stdout

    def check_prediction(self, root, command, targets):
        # The same acceptance rule permits different representations in each tool.
        for exists in (False, True):
            before = state(root)
            prediction = self.operation(command, preview=True)
            self.assertEqual(before, state(root), "Preview modified a file or created a directory")
            self.operation(command)
            after = state(root)
            for path in targets:
                self.assertTrue(path.is_file())
                self.assertIn(str(path), prediction)
                self.assertEqual(path.relative_to(root) in before, exists)
                self.assertIn(path.relative_to(root), after)
            if command[0] == BUILDER:
                self.assertIn("overwrite" if exists else "create", prediction)
                with ZipFile(targets[0]) as archive:
                    self.assertEqual(prediction.splitlines()[1:], archive.namelist())
                    self.assertEqual(len(archive.namelist()), 9)
            else:
                self.assertEqual(prediction.count("Modify: " if exists else "Create: "), len(targets))

    def test_same_rule_two_entry_points(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            package = root / "new folder" / "build"
            self.check_prediction(root, [BUILDER, "--output", package], [package / "telosfold-kit.zip"])
            source = root / "data"
            source.mkdir()
            (source / "notes.md").write_bytes(b"the original contents")
            data = root / "output.json"
            cache = root / "cache.json"
            self.check_prediction(root, [CATALOG, source, "-o", data, "--cache", cache], [cache, data])

    def test_two_valid_ways_to_report_a_blocked_operation(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            blocked = root / "file"
            blocked.write_bytes(b"keep this")
            before = state(root)
            with self.assertRaises(subprocess.CalledProcessError) as raised:
                self.operation([BUILDER, "--output", blocked / "folder"], preview=True)
            self.assertIn("blocked", raised.exception.stderr)
            self.assertEqual(before, state(root))
            source = root / "data"
            source.mkdir()
            before = state(root)
            prediction = self.operation([CATALOG, source, "-o", root / "manifest.json", "--cache", root], preview=True)
            self.assertIn("Blocked:", prediction)
            self.assertIn("Skip:", prediction)
            self.assertEqual(before, state(root))
