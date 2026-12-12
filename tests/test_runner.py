"""Run the full decision path with fixed model replies and trusted synthetic tests."""
from contextlib import redirect_stdout
from io import StringIO
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from telosfold_app.__main__ import main
from telosfold_app.desktop import notes
from telosfold_app.loader import attach
from telosfold_app.project import snapshot
from telosfold_app.runner import apply_run, directory, inputs, install, undo_run
from telosfold_app.verify import observed, verify

OLD = "def identity(x):\n    return x\n"
NEW = OLD + "\ndef twice(x):\n    return x * 2\n"
TEST = """import unittest
import sample

class Capability(unittest.TestCase):
    def test_positive(self):
        self.assertEqual(sample.twice(2), 4)
    def test_counterexample(self):
        self.assertEqual(sample.twice(-2), -4)
"""
BASE_TEST = """import unittest
import sample

class Existing(unittest.TestCase):
    def test_unchanged(self):
        self.assertEqual(sample.identity(3), 3)
"""


def run_fixture(tree, argv):
    # This test-only executor accepts exactly our own unittest fixtures. Production uses Codex sandbox.
    assert argv[1:5] == ["-B", "-m", "unittest", "discover"]
    proc = subprocess.run([sys.executable, *argv[1:]], cwd=tree, stdout=subprocess.PIPE,
                          stderr=subprocess.STDOUT, timeout=15)
    return observed(argv, proc.returncode, proc.stdout.decode(errors="replace"))


def fixture_checks(*args, **kwargs):
    return verify(*args, executor=run_fixture, **kwargs)


def answer(source=NEW, test=TEST, status="candidate"):
    edits = [{"path": "tests/test_twice.py", "find": "", "replace": test}]
    if source != OLD:
        edits.insert(0, {"path": "sample.py", "find": OLD, "replace": source})
    return {"status": status, "edits": edits, "acceptance": "twice(-2) == -4", "outcome": "Use twice.",
            "approach": "multiply", "verification": "two cases", "limitations": "integers"}


class RunnerTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name).resolve()
        self.root = root / "sample"
        (self.root / "tests").mkdir(parents=True)
        self.lib = self.root / "sample.py"
        self.lib.write_bytes(OLD.encode())
        (self.root / "tests/test_identity.py").write_bytes(BASE_TEST.encode())
        self.test = self.root / "tests/test_twice.py"
        self.prompts = []
        home = patch("os.environ", {**os.environ, "TELOSFOLD_HOME": str(root / "local")})
        home.start()
        self.addCleanup(home.stop)

    def attempt(self, *script, **options):
        replies = iter(script or [answer()])

        def generate(folder, prompt, model, timeout):
            self.prompts.append(prompt)
            return next(replies)
        return install(self.root, "double a value", notify=lambda msg: None,
                       generate=generate, evaluate=fixture_checks, **options)

    def test_before_after_review_and_undo(self):
        baseline = snapshot(self.root)
        record = self.attempt(preview=True)
        self.assertEqual(record["status"], "review")
        self.assertEqual(snapshot(self.root), baseline)
        proof = record["attempts"][0]["checks"]
        self.assertEqual([r["exit"] for r in proof["before"]], [1])
        self.assertEqual([r["exit"] for r in proof["after"]], [0, 0])
        self.assertIn("Host checks", notes(record, False))
        self.assertIn("等待写回", notes(record))
        self.assertEqual(apply_run(self.root, record["id"])["status"], "applied")
        self.assertEqual(self.lib.read_bytes(), NEW.encode())
        self.assertTrue(self.test.is_file())
        with self.assertRaises(ValueError):
            apply_run(self.root, record["id"])
        self.assertEqual(undo_run(self.root)["status"], "undone")
        self.assertEqual(snapshot(self.root), baseline)
        with self.assertRaises(ValueError):
            undo_run(self.root)

    def test_error_feedback_uses_original_and_retries(self):
        bad = NEW.replace("* 2", "* 3")
        record = self.attempt(answer(source=bad), answer())
        self.assertEqual(record["status"], "applied")
        self.assertEqual(len(record["attempts"]), 2)
        self.assertIn("<feedback>", self.prompts[1])
        self.assertIn("AssertionError", self.prompts[1])
        self.assertEqual(self.lib.read_bytes(), NEW.encode())

    def test_custom_definition_is_verbatim_and_gates_pending_changes(self):
        attach(self.root)
        folder = self.root / ".telosfold/custom"
        extra = folder / "double.md"
        source = b"Personal definition\r\nApply the operation to signed integers.\r\n"
        extra.write_bytes(source)
        (folder / "other.md").write_bytes(b"THIS FILE MUST NOT BE SENT")
        with redirect_stdout(StringIO()) as text:
            self.assertEqual(main(["-C", str(self.root), "--plan", "double a value"]), 0)
            self.assertEqual(json.loads(text.getvalue())["module"], "custom/double.md")
        record = self.attempt(preview=True)
        self.assertEqual(record["module"], "custom/double.md")
        self.assertIn(source.decode(), self.prompts[0])
        self.assertNotIn("THIS FILE MUST NOT BE SENT", self.prompts[0])
        extra.write_bytes(b"an incompatible new definition")
        with self.assertRaisesRegex(ValueError, "custom protocol"):
            apply_run(self.root)
        self.assertEqual(self.lib.read_bytes(), OLD.encode())
        extra.write_bytes(source)
        apply_run(self.root)
        self.assertEqual(self.lib.read_bytes(), NEW.encode())

    def test_failure_cannot_modify_project(self):
        before = snapshot(self.root)
        record = self.attempt(answer(test=BASE_TEST), answer(source=OLD))
        self.assertEqual(record["status"], "failed")
        self.assertIn("distinguished", record["attempts"][0]["failure"])
        self.assertEqual(snapshot(self.root), before)
        with self.assertRaises(ValueError):
            apply_run(self.root)

    def test_preserves_existing_tests_and_unrelated_user_changes(self):
        record = self.attempt()
        original_test = self.test.read_bytes()
        self.test.write_bytes(original_test + b"# user text")
        with self.assertRaisesRegex(ValueError, "Conflict"):
            undo_run(self.root)
        self.assertEqual(self.lib.read_bytes(), NEW.encode())
        self.test.write_bytes(original_test)
        user = self.root / "notes.md"
        user.write_bytes(b"user notes")
        undo_run(self.root, record["id"])
        self.assertEqual(user.read_bytes(), b"user notes")
        self.assertFalse(self.test.exists())

    def test_drift_and_tampering_reject_application(self):
        record = self.attempt(preview=True)
        self.lib.write_bytes(b"# later")
        with self.assertRaisesRegex(ValueError, "inputs changed"):
            apply_run(self.root)
        self.assertEqual(self.lib.read_bytes(), b"# later")
        self.lib.write_bytes(OLD.encode())
        changes = directory(self.root) / record["id"] / "changes.json"
        changes.write_bytes(changes.read_bytes() + b" ")
        with self.assertRaisesRegex(ValueError, "proposal"):
            apply_run(self.root)
        self.assertFalse(self.test.exists())

    def test_rejects_regression_even_when_feature_works(self):
        regress = NEW.replace("return x\n", "return 0\n")
        record = self.attempt(answer(source=regress), attempts=1)
        self.assertEqual(record["status"], "failed")
        self.assertEqual(self.lib.read_bytes(), OLD.encode())

    def test_skipped_or_empty_tests_never_count_as_success(self):
        for body in ("import unittest\n", TEST.replace("class Capability", '@unittest.skip("later")\nclass Capability')):
            record = self.attempt(answer(test=body), attempts=1)
            self.assertEqual(record["status"], "failed")
        self.assertFalse(self.test.exists())

    def test_already_present_and_blocked(self):
        record = self.attempt(answer(source=OLD, test=BASE_TEST, status="already_present"))
        self.assertEqual(record["status"], "applied")
        self.assertEqual(record["changed"], ["tests/test_twice.py"])
        undo_run(self.root)
        record = self.attempt(answer(status="blocked"))
        self.assertEqual(record["status"], "blocked")
        self.assertFalse(self.test.exists())

    def test_history_diff_and_json_status(self):
        record = self.attempt(preview=True)

        def show(*args):
            with redirect_stdout(StringIO()) as text:
                self.assertEqual(main(["-C", str(self.root), *args]), 0)
                return text.getvalue()
        self.assertEqual(json.loads(show("status", "--json"))["id"], record["id"])
        self.assertEqual(json.loads(show("history", "--json"))[0]["module"], "local")
        self.assertIn("+def twice", show("diff"))
        self.assertIn("applied", show("apply", record["id"]))
        self.assertIn("undone", show("undo"))

    @unittest.skipUnless(shutil.which("git"), "Git is optional")
    def test_git_can_stack_capabilities_without_staging_the_first(self):
        subprocess.run(["git", "init", "-q"], cwd=self.root, check=True)
        subprocess.run(["git", "add", "."], cwd=self.root, check=True)
        self.attempt()
        (self.root / "private.md").write_bytes(b"not part of this run")
        self.assertIn("tests/test_twice.py", inputs(self.root))
        self.assertNotIn("private.md", inputs(self.root))
        self.attempt(answer(status="blocked"))
        self.assertIn("tests/test_twice.py", self.prompts[-1])
        self.assertNotIn("private.md", self.prompts[-1])

    def test_python_and_node_evidence(self):
        py = [sys.executable, "-m", "unittest"]
        js = ["node", "--test", "--test-reporter=tap"]
        self.assertFalse(observed(py, 0, "Ran 0 tests\nOK")["passed"])
        self.assertFalse(observed(py, 0, "Ran 2 tests\nOK (skipped=2)")["passed"])
        self.assertFalse(observed(py, 1, "cannot run")["failed_test"])
        self.assertFalse(observed(js, 0, "# pass 0\n# fail 0")["passed"])
        self.assertTrue(observed(js, 1, "# pass 1\n# fail 1")["failed_test"])
        self.assertTrue(observed(js, 0, "# pass 2\n# fail 0")["passed"])
