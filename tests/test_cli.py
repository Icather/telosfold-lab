import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from telosfold import check_command


ROOT = Path(__file__).resolve().parents[1]
CASE = json.loads((ROOT / "examples/review.json").read_text(encoding="utf8"))
ECHO = [sys.executable, "-I", "-c", "import sys; sys.stdout.buffer.write(sys.stdin.buffer.read())"]
ECHO_CASE = {**CASE, "observe": ["reviewer"], "expect": ["approved", "revise"]}


def cli(*args, cwd=ROOT):
    return subprocess.run(
        [sys.executable, str(ROOT / "telosfold.py"), *args],
        cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=25,
    )


class CommandTests(unittest.TestCase):
    def test_standalone_demos_preserved(self):
        result = cli("--json")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["replay"]["status"], "unchanged")

    def test_cross_language_example_and_frozen_outbox(self):
        for negative in (False, True):
            with self.subTest(negative=negative):
                result = cli("check", "--json", "examples/review.json", "--",
                             "node", "examples/editor.cjs", *(["--replay"] if negative else []))
                self.assertEqual(result.returncode, int(negative), result.stderr)
                record = json.loads(result.stdout)
                self.assertEqual(record["status"], "unchanged" if negative else "observed")
                self.assertEqual(record["observations"][1], ["daylight"] if negative else [])
                self.assertNotIn("log", record)

    def test_unicode_arrays_and_spaces(self):
        with tempfile.TemporaryDirectory() as tmp:
            file = Path(tmp) / "审稿 案例.json"
            case = dict(inputs={"审核者": [{"意见": "发"}]}, member="审核者",
                        replace_with=[{"意见": "改"}], observe=["审核者", 0, "意见"], expect=["发", "改"])
            file.write_text(json.dumps(case, ensure_ascii=False), encoding="utf-8-sig")
            result = cli("--json", "check", str(file), "--", *ECHO, cwd=tmp)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(json.loads(result.stdout)["observations"], ["发", "改", "改", "发"])

    def test_invalid_paths_and_extra_fields(self):
        for override in ({"observe": [-1]}, {"observe": [True]}, {"observe": "reviewer"},
                         {"observe": ["unknown"]}, {"observe": ["author", 1]},
                         {"command": "unused"}, {"inputs": []}):
            with self.subTest(override=override), self.assertRaises(ValueError):
                check_command({**ECHO_CASE, **override}, ECHO)

    def test_command_must_be_explicit_and_separate(self):
        for args in (("check", "examples/review.json"),
                     ("check", "examples/review.json", "--"),
                     ("--", *ECHO), ("check", "examples/review.json", *ECHO)):
            with self.subTest(args=args):
                self.assertEqual(cli(*args).returncode, 2)

    def test_invalid_output_and_runtime_errors_fail_closed(self):
        for code in ("print('invalid')", "print('NaN')", "print('1e999')",
                     "print('{\"x\":1,\"x\":2}')", "raise SystemExit(7)"):
            with self.subTest(code=code):
                result = cli("check", "examples/review.json", "--", sys.executable, "-I", "-c", code)
                self.assertEqual(result.returncode, 2)
                self.assertEqual(result.stdout, b"")
                self.assertNotIn(b"Traceback", result.stderr)

    def test_timeout_is_an_error(self):
        result = cli("check", "examples/review.json", "--timeout", "0.05", "--",
                     sys.executable, "-I", "-c", "import time; time.sleep(5)")
        self.assertEqual(result.returncode, 2)
        self.assertIn(b"timed out", result.stderr)

    def test_root_observation(self):
        case = {**ECHO_CASE, "observe": [],
                "expect": [CASE["inputs"], {**CASE["inputs"], "reviewer": "revise"}]}
        check_command(case, ECHO).require()
