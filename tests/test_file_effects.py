"""No AI or downloads. Only a local, fixed test CLI runs in these disposable directories."""
import json
from pathlib import Path
import subprocess
import stat
import sys
import unittest
from unittest.mock import patch

from telosfold_app import _file_trial, file_effects


TRIAL = {"entry": "writer.py", "args": ["demo/note.txt"], "files": {"demo/note.txt": "Hello \n"}}
SOURCE = """import sys
from pathlib import Path
p = Path(sys.argv[1])
p.with_suffix(".old").write_bytes(p.read_bytes())
p.write_text(p.read_text().strip())
record = p.with_suffix(".note")
"""


def fixture(tree, cmd):
    if cmd[1:] != ["-I", "-B", "telosfold_files.py"]:
        raise ValueError("Unexpected fixture command")
    result = subprocess.run([sys.executable, "-E", "-S", *cmd[1:]], cwd=tree, timeout=20, capture_output=True)
    return {"exit": result.returncode, "tail": (result.stderr or result.stdout).decode("utf8", "replace")}


class OutputTests(unittest.TestCase):
    def test_existing_outputs_and_new_paths_are_separate(self):
        files = {"writer.py": SOURCE}
        trial = file_effects.parse(json.dumps(TRIAL), files)
        before = file_effects.compare(files, trial, executor=fixture)
        self.assertEqual(before, {"created": ["demo/note.old"], "changed": ["demo/note.txt"]})
        for code, expected in [
                ("record.write_text('log')", ["demo/note.note"]),
                ("if record.exists(): record.unlink()\nelse: record.write_text('log')", ["demo/note.note"]),
                ("if record.exists(): sys.exit(2)\nrecord.write_text('log')", []),
                ("if not record.exists(): record.write_text('log')", [])]:
            with self.subTest(code=code):
                outcome = file_effects.compare({"writer.py": SOURCE + code}, trial,
                                               baseline=before, executor=fixture)
                self.assertEqual(outcome["challenged"], ["demo/note.note"])
                self.assertEqual(outcome["damaged"], expected)
                self.assertIn("×" if expected else "✓", file_effects.summary(outcome))

    def test_successful_exit_with_skipped_work_is_separate_from_losing_data(self):
        program = ("from pathlib import Path\n"
                   "if Path('demo/note.note').exists(): raise SystemExit(0)\n"
                   + SOURCE + "record.write_text('log')\n")
        before = file_effects.compare({"writer.py": SOURCE}, TRIAL, executor=fixture)
        result = file_effects.compare({"writer.py": program}, TRIAL, baseline=before, executor=fixture)
        self.assertEqual(result["damaged"], [])
        self.assertEqual(result["skipped"], ["demo/note.note"])
        self.assertIn("×", file_effects.summary(result))

    def test_overwrite_or_removal_can_hide_behind_the_same_list_of_paths(self):
        trial = {**TRIAL, "files": {**TRIAL["files"], "demo/note.note": "from a different tool"}}
        base = file_effects.compare({"writer.py": SOURCE}, trial, executor=fixture)
        for code, damaged in [("record.write_text('one')", True), ("record.unlink()", True),
                              ("record.read_bytes()", False)]:
            report = file_effects.compare({"writer.py": SOURCE + code}, trial, baseline=base, executor=fixture)
            self.assertEqual(report["challenged"], [])
            self.assertEqual(report["damaged"], ["demo/note.note"] if damaged else [])

    def test_a_declared_cancellation_requires_the_right_exit_and_no_writes(self):
        old = "import sys\nassert len(sys.argv) == 2\n" + SOURCE
        trial = {**TRIAL, "original_args": TRIAL["args"], "args": TRIAL["args"] + ["--new"],
                 "keep_all": True, "expected_exit": 2}
        base = file_effects.compare({"writer.py": old}, trial, executor=fixture)
        for code, failed in [("raise SystemExit(2)", False), ("pass", True),
                             (SOURCE + "sys.exit(2)", True),
                             ("open('extra.txt','w').close()\nraise SystemExit(2)", True)]:
            with self.subTest(code=code):
                report = file_effects.compare({"writer.py": code}, trial, baseline=base, executor=fixture)
                self.assertEqual(bool(report["violations"] or report["damaged"]), failed)

    def test_partial_work_and_an_unexplained_nonzero_status_are_different(self):
        source = "from pathlib import Path\nfor p in Path('.').glob('*/in.txt'): p.write_text('done')"
        trial = {**TRIAL, "args": [], "files": {"a/in.txt": "one", "b/in.txt": "two"}}
        base = file_effects.compare({"writer.py": source}, trial, executor=fixture)
        partial = {"writer.py": "from pathlib import Path\nPath('b/in.txt').write_text('done')\nraise SystemExit(1)"}
        with self.assertRaisesRegex(ValueError, "expected status"):
            file_effects.compare(partial, trial, baseline=base, executor=fixture)
        report = file_effects.compare(partial, {**trial, "expected_exit": 1}, baseline=base, executor=fixture)
        self.assertEqual(report["changed"], ["b/in.txt"])
        self.assertEqual(report["damaged"] + report["violations"], [])
        silent = file_effects.compare({"writer.py": "pass"}, trial, baseline=base, executor=fixture)
        self.assertTrue(silent["violations"])

    def test_protect_both_invocations_and_reject_ambiguous_conditions(self):
        for extra in ({"original_args": ["--file=../secret"]}, {"original_args": ["--out=/root"]},
                      {"original_args": None}, {"expected_exit": True}, {"expected_exit": 256},
                      {"expected_exit": -1}, {"keep_all": True}, {"keep_all": 1, "expected_exit": 2}):
            with self.subTest(extra=extra), self.assertRaises(ValueError):
                file_effects.parse(json.dumps({**TRIAL, **extra}), {"writer.py": SOURCE})

    def test_a_read_only_tool_can_gain_its_first_visible_write(self):
        source = "print('unchanged')"
        trial = {**TRIAL, "expected_files": {"collected/a.txt": {"copy_from": "demo/note.txt"}}}
        before = file_effects.compare({"writer.py": source}, trial, executor=fixture)
        self.assertEqual(before, {"created": [], "changed": []})
        normal = ("from pathlib import Path\np = Path('collected/a.txt')\np.parent.mkdir(exist_ok=True)\n"
                  "if not p.exists(): p.write_bytes(Path('demo/note.txt').read_bytes())")
        for code, reason in [(source, "missing file"), (normal.replace("read_bytes()", "read_bytes().strip()"),
                             "file contents differ"), (normal, None)]:
            with self.subTest(reason=reason):
                result = file_effects.compare({"writer.py": code}, trial, baseline=before, executor=fixture)
                self.assertEqual(result["checked"], ["collected/a.txt"])
                if reason:
                    self.assertIn(reason, result["violations"][0])
                else:
                    self.assertFalse(result["damaged"] or result["violations"])
                    self.assertIn("1", file_effects.summary(result))
        overwrite = normal.replace("if not p.exists(): ", "")
        result = file_effects.compare({"writer.py": overwrite}, trial, baseline=before, executor=fixture)
        self.assertEqual(result["damaged"], ["collected/a.txt"])

    def test_authorized_edit_needs_the_whole_expected_result(self):
        base = {"writer.py": "pass"}
        wanted = {"rows": [0, "01", 5], "reviewed": False}
        trial = {**TRIAL, "files": {"book.json": "{}", "notes.txt": "hello"},
                 "expected_files": {"book.json": {"json": wanted}}}
        before = file_effects.compare(base, trial, executor=fixture)
        for data, ok in [('{"reviewed": false, "rows": [0, "01", 5]}', True),
                         ('{"reviewed": 0, "rows": [0, "01", 5]}', False),
                         ('{"reviewed": false, "rows": [5, "01", 0]}', False),
                         ('{"rows": [0, "01", 5]}', False), ('invalid', False),
                         ('{"reviewed": true, "reviewed": false, "rows": [0, "01", 5]}', False)]:
            with self.subTest(data=data):
                code = f"from pathlib import Path\nPath('book.json').write_text({data!r})"
                outcome = file_effects.compare({"writer.py": code}, trial, baseline=before, executor=fixture)
                self.assertEqual(outcome["damaged"], [])
                self.assertEqual(not outcome["violations"], ok)
        other = "from pathlib import Path\nPath('notes.txt').unlink()"
        report = file_effects.compare({"writer.py": other}, trial, baseline=before, executor=fixture)
        self.assertEqual(report["damaged"], ["notes.txt"])

    def test_declared_preservation_alone_does_not_exercise_a_write(self):
        with self.assertRaisesRegex(ValueError, "no observable work"):
            file_effects.compare({"writer.py": "pass"}, {**TRIAL, "expected_files": {
                "demo/note.txt": {"text": TRIAL["files"]["demo/note.txt"]}}}, executor=fixture)

    def test_line_comparison_is_opt_in(self):
        for rule, ok in [({"text": "one\ntwo"}, False), ({"lines": ["one", "two"]}, True)]:
            trial = {**TRIAL, "expected_files": {"demo/note.txt": rule}}
            writer = {"writer.py": "from pathlib import Path\nPath('demo/note.txt').write_bytes(b'one\\r\\ntwo\\r\\n')"}
            outcome = file_effects.compare(writer, trial, baseline={"created": [], "changed": []}, executor=fixture)
            self.assertEqual(not outcome["violations"], ok)

    def test_content_rules_can_never_select_source_or_other_paths(self):
        rule = {"text": "ok"}
        for specs in ({}, {"writer.py": rule}, {"demo/NOTE.txt": rule}, {"../a": rule},
                      {"telosfold_files.json": rule}, {"copy.txt": {"copy_from": "writer.py"}},
                      {"a": {"lines": ["one\ntwo"]}}, {"a": {"text": 3}}, {"a": {"json": float("nan")}},
                      {"a": {"json": 3, "text": "3"}}, {"a": rule, "A": rule}):
            with self.subTest(specs=specs), self.assertRaises(ValueError):
                file_effects.parse(json.dumps({**TRIAL, "expected_files": specs}), {"writer.py": SOURCE})
        with self.assertRaises(ValueError):
            file_effects.parse(json.dumps({**TRIAL, "keep_all": True, "expected_exit": 2,
                                          "expected_files": {"a": rule}}), {"writer.py": SOURCE})

    def test_trial_has_to_cause_a_real_change(self):
        with self.assertRaisesRegex(ValueError, "no observable work"):
            file_effects.compare({"writer.py": "pass"}, TRIAL, executor=fixture)
        with self.assertRaisesRegex(ValueError, "trial failed"):
            file_effects.compare({"writer.py": "raise SystemExit(1)"}, TRIAL, executor=fixture)

    def test_no_source_or_path_collisions(self):
        for change in ({"entry": "unknown.py"}, {"args": ["../data"]}, {"args": ["--out=/tmp/work"]},
                       {"files": {"WRITER.py": "x"}}, {"files": {"../log": "x"}},
                       {"files": {".env": "x"}}, {"files": {}}, {"args": ["C:/file"]}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                file_effects.parse(json.dumps({**TRIAL, **change}), {"writer.py": SOURCE})
        self.assertIsNone(file_effects.parse("", {}))

    def test_effect_budget_is_enforced(self):
        writer = SOURCE + "for i in range(7): Path(f'{i}.txt').write_text('log')"
        with self.assertRaisesRegex(ValueError, "six new outputs"):
            file_effects.compare({"writer.py": writer}, TRIAL, baseline={"created": []}, executor=fixture)

    def test_demo_uses_bundled_inputs_and_no_model(self):
        from telosfold_app import demo
        with patch("telosfold_app.agent.codex", side_effect=AssertionError("Unexpected AI call")):
            rows = demo.run()
        self.assertTrue(demo.verified(rows))
        self.assertIn("未完成", demo.display(rows, True))
        self.assertIn("overwrote", demo.display(rows, False))

    def test_links_are_not_read(self):
        info = unittest.mock.Mock(st_mode=stat.S_IFLNK, st_file_attributes=0)
        with patch.object(Path, "lstat", return_value=info):
            with self.assertRaisesRegex(ValueError, "Linked paths"):
                _file_trial.regular(Path("link"))

    def test_nested_sidecar_checked_and_runner_names_reserved(self):
        writer = SOURCE + "Path('extra').mkdir(exist_ok=True)\nPath('extra/note').write_text('owned')"
        before = file_effects.compare({"writer.py": SOURCE}, TRIAL, executor=fixture)
        report = file_effects.compare({"writer.py": writer}, TRIAL, baseline=before, executor=fixture)
        self.assertEqual(report["damaged"], ["extra/note"])
        with self.assertRaisesRegex(ValueError, "overwrite an input"):
            file_effects.compare({"writer.py": writer, "telosfold_files.py": "pass"}, TRIAL, executor=fixture)
