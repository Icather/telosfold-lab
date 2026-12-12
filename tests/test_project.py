"""File boundary, optimistic write and recovery tests. No model calls."""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from telosfold_app import project
from telosfold_app.project import apply_edits, snapshot, transfer, valid_path


def edit(path, old, new):
    return dict(path=path, find=old, replace=new)


class ProjectTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve() / "sample"
        self.root.mkdir()
        self.main = self.root / "tool.py"
        self.main.write_bytes(b"size = 1\r\nprint(size)\r\n")

    def test_invalid_names_and_edits(self):
        for name in ("", "a//b", "../x", "a/./b", "a/../b", ".git/config", ".env.dev", "AGENTS.md",
                     "a.", "out/ file", "dir/CON", "/etc/file", "x\\file", "bin.exe", "a:b", "a\0b"):
            with self.subTest(name=name), self.assertRaises(ValueError):
                valid_path(name)
        original = {"main.py": "x x\n", "tests/test_a.py": "important", "evidence/items.json": "original"}
        for proposal in (edit("main.py", "x", "y"), edit("main.py", "absent", "new"),
                         edit("main.py", "", "y"), edit("Main.py", "", "bad"),
                         edit("tests/test_a.py", "important", "skip"),
                         edit("evidence/items.json", "original", "changed"),
                         edit("main.py", "x x", " "), edit("empty.py", "", "")):
            with self.assertRaises(ValueError):
                apply_edits(original, [proposal])
        self.assertEqual(original["main.py"], "x x\n")

    def test_exclusions_and_credential_stop(self):
        for name in (".env.production", "secrets.yml", "auth.json", "AGENTS.md", "token.json", "media.png"):
            (self.root / name).write_bytes(b"do not include")
        (self.root / "binary.raw").write_bytes(b"\x00")
        (self.root / ".venv").mkdir()
        (self.root / ".venv/private.py").write_bytes(b"private")
        self.assertEqual(list(snapshot(self.root)), ["tool.py"])
        self.main.write_bytes(b"gh" + b"p_" + b"x"*31)
        with self.assertRaisesRegex(ValueError, "credential"):
            snapshot(self.root)

    def test_limits(self):
        self.main.write_bytes(b"x" * (project.LIMIT + 1))
        with self.assertRaisesRegex(ValueError, "budget"):
            snapshot(self.root)

    def test_exact_match_and_newlines(self):
        before = snapshot(self.root)
        after = apply_edits(before, [edit("tool.py", "size = 1\n", "size = 2\n"),
                                     edit("tool.py", "size = 2", "size = 3")])
        self.assertEqual(after["tool.py"], "size = 3\r\nprint(size)\r\n")
        self.assertEqual(self.main.read_bytes(), before["tool.py"].encode())

    def test_links_cannot_redirect_writes(self):
        outside = self.root.parent / "other"
        outside.mkdir()
        try:
            (self.root / "sub").symlink_to(outside, target_is_directory=True)
        except OSError:
            if os.name != "nt":
                raise
            import _winapi
            _winapi.CreateJunction(str(outside), str(self.root / "sub"))
        with self.assertRaises(ValueError):
            transfer(self.root, {"sub/new.txt": {"before": None, "after": "new"}})
        self.assertFalse((outside / "new.txt").exists())

    def test_preflight_does_not_partially_write(self):
        data = self.main.read_bytes().decode()
        changes = {"new.py": {"before": None, "after": "new"},
                   "tool.py": {"before": "drift", "after": "updated"}}
        with self.assertRaisesRegex(ValueError, "Conflict"):
            transfer(self.root, changes)
        self.assertFalse((self.root / "new.py").exists())
        self.assertEqual(self.main.read_bytes().decode(), data)

    def test_rollback_after_failed_second_write(self):
        old = self.main.read_bytes()
        changes = {"tool.py": {"before": old.decode(), "after": "updated"},
                   "other.py": {"before": None, "after": "new"}}
        replace = project.replace_file

        def write(path, data):
            if path.name == "other.py":
                raise OSError("simulated write failure")
            replace(path, data)
        with patch.object(project, "replace_file", side_effect=write), self.assertRaises(OSError):
            transfer(self.root, changes)
        self.assertEqual(self.main.read_bytes(), old)
        self.assertFalse((self.root / "other.py").exists())

    @unittest.skipUnless(shutil.which("git"), "Git is optional")
    def test_git_uses_only_tracked_working_files_and_specific_additions(self):
        subprocess.run(["git", "init", "--quiet"], cwd=self.root, check=True)
        subprocess.run(["git", "add", "tool.py"], cwd=self.root, check=True)
        self.main.write_bytes(b"current")
        (self.root / "untracked.txt").write_bytes(b"my notes")
        (self.root / "created.py").write_bytes(b"from a previous run")
        self.assertEqual(snapshot(self.root), {"tool.py": "current"})
        self.assertEqual(set(snapshot(self.root, ["created.py"])), {"tool.py", "created.py"})
