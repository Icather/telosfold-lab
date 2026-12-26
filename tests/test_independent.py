"""Regression tests for the independent acceptance workflow."""

from contextlib import redirect_stderr, redirect_stdout
from functools import partial
from io import StringIO
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch

from telosfold_app.__main__ import main
from telosfold_app.agent import diagnostic
from telosfold_app.independent import expected, measure
from telosfold_app.intent import recipient
from telosfold_app.runner import apply_run, install, recheck, undo_run
from telosfold_app.verify import observed, verify


OWNER = "甲组（试飞班）"
OTHER = "乙组（试飞班）"
IDEA = f"请给{OWNER}加上课程预览。"
OLD = "def label(group):\n    return group\n"
GOOD = OLD + f"\ndef preview(group):\n    return 'lesson-A' if group == {OWNER!r} else None\n"
WRONG = GOOD.replace(f"group == {OWNER!r}", f"group in ({OWNER!r}, {OTHER!r})")
TEST_PATH = "tests/test_preview.py"
SELF_TEST = f"""import unittest
import sample

class Preview(unittest.TestCase):
    def test_requester_sees_lesson(self):
        preview = getattr(sample, 'preview', lambda group: None)
        self.assertEqual(preview({OWNER!r}), 'lesson-A')
"""
OBSERVER = f"""import sample

def observe():
    preview = getattr(sample, 'preview', lambda group: None)
    return {{
        'use': {{'lesson': preview({OWNER!r})}},
        'boundary': {{'lesson': preview({OTHER!r})}},
        'preserve': {{'label': sample.label({OTHER!r})}},
    }}
"""


def ready_plan(**changes):
    return {
        "status": "ready", "subject": OWNER, "basis": f"原文“{OWNER}”及 sample.py 的 label。",
        "interface": "sample.preview(group) -> str | None",
        "use": "目标组看到课程", "boundary": "相似名称的组看不到课程",
        "preserve": "原有组名查询正常", "question": "", "language": "python",
        "expected": json.dumps({"use": {"lesson": "lesson-A"}, "boundary": {"lesson": None},
                                "preserve": {"label": OTHER}}, ensure_ascii=False),
        "source": OBSERVER,
        **changes,
    }


def execute_fixture(tree, argv):
    allowed = (["-B", "telosfold_observer.py"],
               ["-B", "-m", "unittest", "discover", "-s", "tests", "-p", "test_preview.py"])
    if argv[0] != sys.executable or argv[1:] not in allowed:
        raise AssertionError(f"Unexpected fixture command: {argv[1:]}")
    result = subprocess.run([argv[0], "-E", "-S", *argv[1:]], cwd=tree,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                            encoding="utf-8", errors="replace", timeout=15)
    return observed(argv, result.returncode, result.stdout)


class IndependentTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        workspace = Path(temp.name).resolve()
        self.root = workspace / "project"
        self.root.mkdir()
        self.sample = self.root / "sample.py"
        self.sample.write_bytes(OLD.encode())
        self.generated = self.root / TEST_PATH
        self.plan = ready_plan()
        self.events = []
        self.prompts = []
        self.trees = []
        for name, value in (("TELOSFOLD_HOME", str(workspace / "state")),
                            ("TELOSFOLD_PYTHON", sys.executable)):
            if name in os.environ:
                self.addCleanup(os.environ.__setitem__, name, os.environ[name])
            else:
                self.addCleanup(os.environ.pop, name, None)
            os.environ[name] = value
        for target in ("telosfold_app.agent.codex", "telosfold_app.verify.codex"):
            guard = patch(target, side_effect=AssertionError("Expected a local fixture"))
            guard.start()
            self.addCleanup(guard.stop)

    def run_install(self, *sources, **options):
        candidates = iter(sources or (GOOD,))
        idea = options.pop("idea", IDEA)
        original = self.sample.read_bytes().decode("utf-8")

        def examiner(folder, request, model, timeout):
            self.events.append("examine")
            if options.get("answer_to"):
                self.assertIn(IDEA, request)
                self.assertIn("User decision", request)
                self.assertIn(idea, request)
            else:
                self.assertIn(json.dumps(IDEA, ensure_ascii=False), request)
            self.assertIn(json.dumps({"sample.py": original}, ensure_ascii=False), request)
            self.plan_path = folder.parent / "independent.json"
            return dict(self.plan)

        def observe(files, plan):
            self.events.append("observe")
            self.assertEqual(plan, self.plan)
            self.assertEqual(json.loads(self.plan_path.read_text(encoding="utf-8")), self.plan)
            self.trees.append(dict(files))
            return measure(files, plan, executor=execute_fixture)

        def generate(folder, request, model, timeout):
            self.events.append("generate")
            self.prompts.append(request)
            self.assertEqual(json.loads(self.plan_path.read_text(encoding="utf-8")), self.plan)
            return {"status": "candidate", "edits": [
                {"path": "sample.py", "find": original, "replace": next(candidates)},
                {"path": TEST_PATH, "find": "", "replace": SELF_TEST},
            ]}

        def evaluate(*args, **kwargs):
            self.events.append("evaluate")
            return verify(*args, **kwargs, executor=execute_fixture)

        return install(self.root, idea, independent_check=True, examiner=examiner, observe=observe,
                       generate=generate, evaluate=evaluate, notify=lambda _: None, **options)

    def assert_original(self):
        self.assertEqual(self.sample.read_bytes(), OLD.encode())
        self.assertFalse(self.generated.exists())

    def test_pending_examiner_stops_before_observation_or_implementation(self):
        for status in ("needs_decision", "unsupported"):
            with self.subTest(status=status):
                self.events.clear()
                self.plan = ready_plan(status=status, language="none", expected="", source="",
                                       question="哪个组应当看到课程？")
                result = self.run_install()
                self.assertEqual(result["status"], "blocked")
                self.assertEqual(result["independent"]["question"], self.plan["question"])
                self.assertEqual(result["attempts"], [])
                self.assertEqual(self.events, ["examine"])
                self.assert_original()

    def test_original_control_failure_stops_before_implementation(self):
        values = expected(self.plan)
        values["preserve"]["label"] = OWNER
        self.plan["expected"] = json.dumps(values)
        result = self.run_install()
        self.assertEqual(result["status"], "blocked")
        self.assertFalse(result["independent"]["before"]["match"]["preserve"])
        self.assertEqual(result["attempts"], [])
        self.assertEqual(self.events, ["examine", "observe"])
        self.assert_original()

    def test_wrong_scope_passes_self_test_but_cannot_write_back(self):
        result = self.run_install(WRONG, attempts=1)
        self.assertEqual(result["status"], "failed")
        attempt, = result["attempts"]
        self.assertTrue(attempt["checks"]["before"][0]["failed_test"])
        self.assertTrue(all(check["passed"] for check in attempt["checks"]["after"]))
        self.assertEqual(attempt["independent"]["match"],
                         {"use": True, "boundary": False, "preserve": True})
        self.assertEqual(attempt["independent"]["actual"]["boundary"], {"lesson": "lesson-A"})
        with self.assertRaises(ValueError):
            apply_run(self.root, result["id"])
        self.assert_original()

    def test_examiner_goes_first_and_retry_reuses_frozen_plan_and_original(self):
        result = self.run_install(WRONG, GOOD, preview=True)
        self.assertEqual(result["status"], "review")
        self.assertEqual(self.events, ["examine", "observe", "generate", "evaluate", "observe",
                                       "generate", "evaluate", "observe"])
        self.assertEqual(self.trees, [{"sample.py": src} for src in (OLD, WRONG, GOOD)])
        failed, passed = result["attempts"]
        self.assertFalse(failed["independent"]["passed"])
        self.assertTrue(passed["independent"]["passed"])
        self.assertEqual(result["idea"], IDEA)
        self.assertEqual(result["independent"]["recipient"], OWNER)
        first, retry = self.prompts
        self.assertIn(self.plan["interface"], first)
        self.assertNotIn(self.plan["boundary"], first)
        for prompt in self.prompts:
            self.assertIn(json.dumps(IDEA, ensure_ascii=False), prompt)
            self.assertIn(json.dumps({"sample.py": OLD}), prompt)
            self.assertNotIn("def observe():", prompt)
        self.assertIn(self.plan["boundary"], retry)
        self.assert_original()

    def test_explicit_recipient_preserves_original_span(self):
        self.assertEqual(recipient(IDEA), OWNER)
        self.assertEqual(recipient(f"给{OWNER}和{OTHER}加上课程预览。"), "")
        self.assertEqual(recipient(f"如果给{OWNER}加上课程预览"), "")

    def test_preview_apply_recheck_current_behavior_and_undo(self):
        result = self.run_install(preview=True)
        ident = result["id"]
        self.assertEqual(result["status"], "review")
        self.assert_original()
        self.assertEqual(apply_run(self.root, ident)["status"], "applied")
        self.assertEqual(self.sample.read_bytes(), GOOD.encode())
        self.assertEqual(self.generated.read_bytes(), SELF_TEST.encode())

        local_recheck = partial(recheck, observe=partial(measure, executor=execute_fixture))
        with patch("telosfold_app.__main__.recheck", local_recheck):
            for current, code in ((GOOD, 0), (WRONG, 1)):
                with self.subTest(code=code), redirect_stdout(StringIO()) as output:
                    self.sample.write_bytes(current.encode())
                    self.assertEqual(main(["-C", str(self.root), "recheck", ident, "--json"]), code)
                    check = json.loads(output.getvalue())
                    self.assertEqual(check["id"], ident)
                    self.assertEqual(check["expected"], expected(self.plan))
                    self.assertEqual(check["match"],
                                     {"use": True, "boundary": code == 0, "preserve": True})
                    self.assertEqual(self.sample.read_bytes(), current.encode())
        self.sample.write_bytes(GOOD.encode())
        self.assertEqual(undo_run(self.root, ident)["status"], "undone")
        self.assert_original()
        with self.assertRaises(ValueError):
            local_recheck(self.root, ident)

    def test_new_output_collision_invalidates_an_otherwise_passing_result(self):
        self.plan["file_trial"] = json.dumps({"entry": "sample.py", "args": ["lesson.txt"],
                                               "files": {"lesson.txt": "sample"}})
        change = {"created": ["lesson.sidecar"], "changed": ["lesson.txt"],
                  "challenged": ["lesson.sidecar"], "damaged": ["lesson.sidecar"]}
        before = {"created": [], "changed": ["lesson.txt"]}
        safe = {**change, "damaged": []}
        compare = Mock(side_effect=[before, change, safe])
        result = self.run_install(GOOD, GOOD, compare=compare, preview=True)
        self.assertEqual(result["status"], "review")
        first, second = result["attempts"]
        self.assertTrue(all(first["independent"]["match"].values()))
        self.assertFalse(first["independent"]["passed"])
        self.assertEqual(second["independent"]["file_effects"], safe)
        self.assertIn("lesson.sidecar", self.prompts[1])
        self.assertNotIn("lesson.sidecar", self.prompts[0])
        self.assertEqual(compare.call_args.kwargs["baseline"], before)
        apply_run(self.root, result["id"])
        replay = recheck(self.root, result["id"], observe=partial(measure, executor=execute_fixture),
                         compare=Mock(return_value=change))
        self.assertFalse(replay["passed"])
        self.assertEqual(replay["file_effects"]["damaged"], ["lesson.sidecar"])

    def test_audit_is_read_only_can_replay_and_cannot_be_applied(self):
        for source, status in ((OLD, "mismatch"), (GOOD, "confirmed")):
            self.sample.write_bytes(source.encode())
            result = self.run_install(audit_only=True)
            self.assertEqual(result["status"], status)
            self.assertEqual(result["attempts"], [])
            self.assertEqual(self.sample.read_bytes(), source.encode())
            self.assertFalse(self.generated.exists())
            with self.assertRaises(ValueError):
                apply_run(self.root, result["id"])
            check = recheck(self.root, result["id"], observe=partial(measure, executor=execute_fixture))
            self.assertEqual(check["passed"], status == "confirmed")
        self.assertNotIn("generate", self.events)

    def test_audit_rejects_commands_and_other_write_options(self):
        for more in (["init"], ["detach"], ["apply"], ["undo"], ["--preview", IDEA],
                     ["--check", "python a.py", IDEA]):
            with redirect_stderr(StringIO()):
                self.assertEqual(main(["-C", str(self.root), "--audit", *more]), 2)
        self.assert_original()
        self.assertFalse((self.root / ".telosfold").exists())

    def test_answer_keeps_preview_and_selected_capability(self):
        self.plan = ready_plan(status="needs_decision", question="谁使用？",
                               expected="", language="none", source="")
        question = self.run_install(preview=True)
        self.plan = ready_plan()
        result = self.run_install(idea="甲组，另一个组用 undo", answer_to=question["id"])
        self.assertEqual(result["answer_to"], question["id"])
        self.assertEqual(result["selection_idea"], IDEA)
        self.assertEqual(result["protocols"], question["protocols"])
        self.assertEqual(result["status"], "review")
        self.assert_original()

    def test_answer_guards_audit_mode_and_source_changes(self):
        self.plan = ready_plan(status="needs_decision", question="哪个组？",
                               expected="", language="none", source="")
        question = self.run_install(audit_only=True)
        self.plan = ready_plan()
        with self.assertRaisesRegex(ValueError, "same mode"):
            self.run_install(idea="甲组", answer_to=question["id"])
        self.sample.write_bytes(GOOD.encode())
        with self.assertRaisesRegex(ValueError, "project changed"):
            self.run_install(idea="甲组", answer_to=question["id"], audit_only=True)
        self.sample.write_bytes(OLD.encode())
        result = self.run_install(idea="甲组", answer_to=question["id"], audit_only=True)
        self.assertEqual(result["status"], "mismatch")
        self.assert_original()

    def test_recheck_matches_preview_without_project_edits(self):
        original = """from pathlib import Path

def label(group):
    folders = sorted(p.name for p in Path('.').iterdir() if p.is_dir())
    return f'{group}: {folders}'
"""
        self.sample.write_bytes(original.encode())
        values = expected(self.plan)
        values["preserve"]["label"] = f"{OTHER}: []"
        self.plan["expected"] = json.dumps(values)
        candidate = original + GOOD.removeprefix(OLD)

        preview = self.run_install(candidate, preview=True)
        self.assertEqual(preview["status"], "review")
        apply_run(self.root, preview["id"])
        check = recheck(self.root, preview["id"],
                        observe=partial(measure, executor=execute_fixture))
        self.assertEqual(check["actual"], preview["attempts"][0]["independent"]["actual"])

    def test_changed_plan_blocks_apply_and_recheck(self):
        ident = self.run_install(preview=True)["id"]
        saved = self.plan_path.read_bytes()
        edited = ready_plan(source=OBSERVER + "# changed after approval\n")
        self.plan_path.write_text(json.dumps(edited), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "plan changed"):
            apply_run(self.root, ident)
        self.assert_original()

        self.plan_path.write_bytes(saved)
        self.assertEqual(apply_run(self.root, ident)["status"], "applied")
        self.plan_path.write_text(json.dumps(edited), encoding="utf-8")
        observer = Mock(side_effect=AssertionError("Edited plan must not run"))
        with self.assertRaisesRegex(ValueError, "plan changed"):
            recheck(self.root, ident, observe=observer)
        observer.assert_not_called()
        self.assertEqual(self.sample.read_bytes(), GOOD.encode())


class ObservationTests(unittest.TestCase):
    def test_escaped_diagnostics_do_not_expose_local_prefixes(self):
        tree = r"C:\Users\TestUser\AppData\Local\Temp\trial-abc"
        for prefix in (tree, tree.replace("\\", "\\\\"), tree.lower().replace("\\", "/")):
            with self.subTest(prefix=prefix):
                detail = diagnostic(prefix + r"\tests\case.cjs:7", tree)
                self.assertEqual(detail, r"<project>\tests\case.cjs:7")
        self.assertNotIn(str(Path.home()), diagnostic(json.dumps(str(Path.home() / "abc"))))
        self.assertIn("withheld", diagnostic("ghp_" + "x" * 36))

    def test_empty_results_or_groups_are_rejected(self):
        plan = ready_plan()
        for output in ("", "{}", '{"use": {}, "boundary": {}, "preserve": {}}'):
            with self.subTest(output=output), self.assertRaises(ValueError):
                measure({"sample.py": OLD}, plan, executor=lambda *args: {"exit": 0, "tail": output})

    def test_observations_compare_json_types_and_ignore_key_order(self):
        values = expected(ready_plan())
        values["use"] = {"count": 1, "label": "lesson-A"}
        plan = ready_plan(expected=json.dumps(values))
        for count, matches in ((1, True), (True, False), ("1", False)):
            with self.subTest(count=count):
                actual = {**values, "use": {"label": "lesson-A", "count": count}}
                result = measure({"sample.py": OLD}, plan, executor=lambda *args: {
                    "exit": 0, "tail": json.dumps(actual)})
                self.assertEqual(result["match"], {"use": matches, "boundary": True, "preserve": True})
                self.assertEqual(result["passed"], matches)
