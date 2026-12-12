"""Compare a log check with an outbox check in three deterministic workflows.

Install the optional packages in examples/frameworks.txt and run
python evidence/frameworks.py --check from the repository root.
"""
import argparse
from importlib.metadata import version
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory


ROOT = Path(__file__).resolve().parents[1]
CASE = ROOT / "examples/review.json"
PROGRAMS = {
    "JavaScript": ["node", "examples/editor.cjs"],
    "LangGraph": [sys.executable, "examples/langgraph_review.py"],
    "OpenAI Agents SDK": [sys.executable, "examples/agents_review.py"],
}


def exercise(file, program, stale):
    command = [sys.executable, "telosfold.py", "check", "--json", str(file), "--", *program]
    if stale:
        command.append("--replay")
    process = subprocess.run(command, cwd=ROOT, stdout=subprocess.PIPE, timeout=150)
    if process.returncode not in (0, 1):
        raise RuntimeError(f"Check failed to execute, exit {process.returncode}")
    report = json.loads(process.stdout)
    if (process.returncode == 0) != (report["status"] == "observed"):
        raise RuntimeError("CLI status and exit code differ")
    return {"status": report["status"], "ABBA": report["observations"]}


def measure():
    case = json.loads(CASE.read_text(encoding="utf-8"))
    log_case = {**case, "observe": ["log", "reviewer"], "expect": ["approved", "revise"]}
    rows = []
    with TemporaryDirectory() as tmp:
        log = Path(tmp) / "log-only.json"
        log.write_text(json.dumps(log_case), encoding="utf-8")
        for name, program in PROGRAMS.items():
            print(f"Checking {name}", file=sys.stderr, flush=True)
            for stale in (False, True):
                logged = exercise(log, program, stale)
                queued = exercise(CASE, program, stale)
                expected = "unchanged" if stale else "observed"
                if logged["status"] != "observed" or queued["status"] != expected:
                    raise RuntimeError(f"Unexpected result for {name}, stale={stale}")
                rows.append({
                    "implementation": name, "decision": "stale" if stale else "current",
                    "log": logged, "outbox": queued,
                })
    return {
        "packages": {name: version(name) for name in ("langgraph", "openai-agents")},
        "case": case,
        "log_check": {"observe": log_case["observe"], "expect": log_case["expect"]},
        "rows": rows,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Compare every observation to the published data")
    flags = parser.parse_args()
    data = measure()
    if flags.check:
        expected = json.loads((ROOT / "docs/data/reviews.json").read_text(encoding="utf-8"))
        if data != expected:
            raise SystemExit("Results differ from the checked-in data")
        print("Reproduced 12 checks in 48 workflow runs.")
    else:
        print(json.dumps(data, indent=2, ensure_ascii=True))
