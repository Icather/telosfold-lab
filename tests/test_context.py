"""Only synthetic fixtures. These checks make no model calls."""
from contextlib import redirect_stdout, redirect_stderr
from io import StringIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from telosfold_app import independent, layout, trial_format, file_effects
from telosfold_app.__main__ import main


def example():
    return {
        "entry": "notes.py", "args": ["a.json", "--write", "b.json"], "original_args": ["a.json"],
        "files": [{"path": "a.json", "content": "[]"}, {"path": "b.json", "content": '{"rows":[]}'}],
        "expected_exit": -1, "keep_all": False,
        "expected_files": [{"path": "b.json", "kind": "json", "value": '{"rows":[true]}'},
                           {"path": "notes.txt", "kind": "lines", "value": "one\ntwo\n"}]}


class TestInputs(TestCase):
    def test_model_uses_typed_fields_converted_to_a_portable_plan(self):
        structured = example()
        files = {"notes.py": "pass"}
        with patch.object(independent, "structured", return_value={"file_trial": structured, "examples": []}):
            plan = independent.propose(None, "", None, 1)
        trial = file_effects.parse(plan["file_trial"], files)
        self.assertEqual(trial["expected_files"]["b.json"], {"json": {"rows": [True]}})
        self.assertEqual(trial["expected_files"]["notes.txt"], {"lines": ["one", "two"]})
        self.assertNotIn("expected_exit", trial)
        self.assertEqual(trial_format.pack(None), "")
        self.assertFalse(independent.RESULT["properties"]["file_trial"]["anyOf"][1]["additionalProperties"])

    def test_broken_or_duplicate_entries_never_fall_back_to_no_trial(self):
        for bad in ({"expected_exit": False}, {"files": example()["files"] * 2},
                    {"expected_files": [{"path":"b.json","kind":"json","value":"[] []"}]},
                    {"expected_files": [{"path":"b.json","kind":"unknown","value":""}]},
                    {"expected_files": [{"path":"b.json","kind":"json","value":"{\"k\":0,\"k\":1}"}]},
                    {"examples": []}, {"files": ["bad"]}):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                trial_format.pack({**example(), **bad})

    def test_referenced_examples_have_to_exist_and_match(self):
        good = [{"project":"layouts/note.json","fixture":"b.json"}]
        files = {"layouts/note.json": '\ufeff{"title":"example","rows":[]}'}
        trial = json.loads(trial_format.pack(example()))
        independent.check_examples(good,files,trial)
        # Matching outer types say nothing about a missing key.
        independent.check_examples(good,{"layouts/note.json":'{"other":"text"}'},trial)
        for cites, project, exercise in (
                (good, {}, trial), (good, files, None), (good*2, files, trial),
                (good, {"layouts/note.json":"[]"}, trial),
                ([{"project":"layouts/note.json","fixture":"notes.txt"}],files,trial),
                ([{"project":"ghost.json","fixture":"b.json"}],files,trial),
                ([{"project":"other.txt","fixture":"b.json"}],{"other.txt":"{}"},trial),
                (None, files, trial)):
            with self.subTest(cites=cites), self.assertRaises(ValueError):
                independent.check_examples(cites,project,exercise)

    def test_local_layout_keeps_field_names_but_no_values_or_filenames(self):
        with TemporaryDirectory() as base:
            p=Path(base)/"private-example.json"
            p.write_text('{"rows":[{"label":"private-value","count":343,"ok":true,"note":null},'
                         '{"another":"ignored"}],"empty":[]}',encoding="utf-8")
            result=layout.outline(p)
            self.assertEqual(json.loads(result),{"rows":[{"label":"string","count":"number",
                                                         "ok":"boolean","note":"null"}],"empty":[]})
            for lang in (True,False):
                text=layout.example_answer(p,lang)
                self.assertNotIn("private",text)
                self.assertIn(result,text)
            out=StringIO()
            with patch("telosfold_app.__main__.install") as install, redirect_stdout(out):
                self.assertEqual(main(["--json-shape",str(p)]),0)
                install.assert_not_called()
            self.assertEqual(out.getvalue().strip(),result)
            with redirect_stderr(StringIO()):
                self.assertEqual(main(["--json-shape",str(p),"also implement"]),2)
            self.assertEqual(list(p.parent.iterdir()),[p])

    def test_no_shape_for_sensitive_invalid_or_overlarge_inputs(self):
        with TemporaryDirectory() as base:
            for name,body in (("file.json",'{"a":1,"a":2}'),("file.json","null"),
                              ("file.json","["*12+"]"*12),("file.json"," "*1000001),
                              ("secret.txt","{}"),("credentials.json","{}"),
                              ("file.json",'{"x":"sk-'+"x"*36+'"}')):
                f=Path(base)/name
                f.write_text(body,encoding="utf8")
                with self.subTest(name=name), self.assertRaises(ValueError):
                    layout.outline(f)
