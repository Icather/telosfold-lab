"""Carry a named Markdown definition through the loader and audit its saved example."""
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from zipfile import ZipFile

from examples.extensions.build_finder import build
from examples.extensions.finder.desktop import find_groups
from telosfold_app.loader import attach, detach
from telosfold_app.runner import resolve_protocols

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "examples/extensions/finder"
CUSTOM = ROOT / "examples/extensions/去重.md"
FILES = {"alpha.txt": b"abc", "nested/copy.csv": b"abc", "new.bin": b"abc",
         "nested/alpha.txt": b"xyz", "empty1": b"", "empty2": b"", "notes.txt": b"abc\n"}


def populate(root, reverse=False):
    (root / "nested").mkdir(parents=True)
    for name in sorted(FILES, reverse=reverse):
        (root / name).write_bytes(FILES[name])


def state(folder):
    return {p.relative_to(folder).as_posix(): (p.read_bytes(), p.stat().st_mtime_ns)
            for p in folder.rglob("*") if p.is_file()}


class ExtensionTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.source = self.root / "data"
        populate(self.source)

    def run_tool(self, folder, *options):
        target = self.root / "output.json"
        subprocess.run([sys.executable, "-B", "-X", "utf8", APP / "catalog.py", folder,
                        "-o", target, *options], check=True, capture_output=True, timeout=15)
        return json.loads(target.read_text(encoding="utf8"))

    def test_extension_lifecycle(self):
        original = CUSTOM.read_bytes()
        self.assertEqual(sha256(original).hexdigest(),
                         "69804e2baa4f6008ce4a672d346b7956e3ceea1bd14785336eeb01a26de8eed0")
        attach(self.root)
        loaded = self.root / ".telosfold/custom/去重.md"
        shutil.copyfile(CUSTOM, loaded)
        goal = "给这个清单工具装上去重。"
        names, added = resolve_protocols(self.root, goal)
        self.assertEqual(names, ())
        self.assertEqual(added["custom/去重.md"].encode(), original)
        loaded.unlink()
        self.assertEqual(resolve_protocols(self.root, goal), (("local",), {}))
        detach(self.root)
        self.assertFalse((self.root / ".telosfold").exists())

    def test_complete_groups_path_coverage_and_changed_contents(self):
        before = state(self.source)
        ordinary = self.run_tool(self.source)
        self.assertEqual(set(ordinary), set(FILES))
        grouped = self.run_tool(self.source, "--deduplicate")
        self.assertEqual(len(grouped), 4)
        observed = {}
        for representative, info in grouped.items():
            paths = [representative, *info.get("duplicates", [])]
            for path in paths:
                self.assertNotIn(path, observed)
                observed[path] = sha256(FILES[path]).hexdigest()
                self.assertEqual(observed[path], info["sha256"])
        self.assertEqual(set(observed), set(FILES))
        self.assertNotEqual(observed["nested/alpha.txt"], observed["alpha.txt"])
        self.assertEqual(state(self.source), before)
        other = self.root / "other"
        populate(other, True)
        self.assertEqual(self.run_tool(other, "--deduplicate"), grouped)
        (other / "new.bin").write_bytes(b"abd")
        self.assertEqual(len(self.run_tool(other, "--deduplicate")), 5)
        empty = self.root / "empty"
        empty.mkdir()
        self.assertEqual(self.run_tool(empty, "--deduplicate"), {})

    def test_read_only_window_uses_the_same_groups(self):
        before = state(self.source)
        total, groups, skipped = find_groups(self.source)
        self.assertEqual(total, 7)
        self.assertEqual(groups, [(3, ["alpha.txt", "nested/copy.csv", "new.bin"]),
                                  (0, ["empty1", "empty2"])])
        self.assertEqual(skipped, [])
        self.assertIsNone(find_groups(self.source, cancelled=lambda: True))
        self.assertEqual(state(self.source), before)

    def test_packaged_extension_and_cli(self):
        app, definition = build(self.root / "out")
        self.assertEqual(definition.read_bytes(), CUSTOM.read_bytes())
        with ZipFile(app) as z:
            self.assertEqual(z.read("catalog.py"), (APP / "catalog.py").read_bytes())
            self.assertEqual(z.read("dedup.md"), definition.read_bytes())
            self.assertEqual(set(z.namelist()), {"__main__.py", "catalog.py", "desktop.py", "LICENSE", "dedup.md"})
        output = self.root / "report.json"
        subprocess.run([sys.executable, "-B", app, self.source, "-o", output, "--deduplicate"],
                       capture_output=True, check=True, timeout=12)
        self.assertEqual(json.loads(output.read_text(encoding="utf8")), self.run_tool(self.source, "--deduplicate"))
