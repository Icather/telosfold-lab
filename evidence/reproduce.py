"""Replay the released programs and both offline protocol revisions without a model."""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

from check_inventory import verify as inventory, require
from check_library import check as library

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "docs/data/adaptations.json"
OLD = ROOT / "evidence/revisions"
CASES = ROOT / "examples/capabilities"


def tests(folder):
    run = subprocess.run([sys.executable, "-B", "-m", "unittest", "discover", "-s", "tests"],
                         cwd=folder, capture_output=True, timeout=60)
    if run.returncode or b"Ran 0 tests" in run.stderr:
        raise RuntimeError(f"{folder.name} test failure {run.stderr[-800:]!r}")
    print(f"{folder.parent.name}/{folder.name} · {run.stderr.decode(errors='replace').split('Ran ')[-1].split(' in ')[0]}")


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def results():
    for folder in (ROOT / "starter", CASES / "inventory", CASES / "filter",
                   CASES / "library-base", OLD / "library", CASES / "library"):
        tests(folder)
    for folder in (CASES / "inventory", CASES / "filter"):
        require(digest(folder / "tests/test_catalog.py") == digest(ROOT / "starter/tests/test_catalog.py"),
                "The original inventory test was changed")
    require(digest(CASES / "library/tests/test_shelf.py") == digest(CASES / "library-base/tests/test_shelf.py"),
            "The original shelf test was changed")
    first = OLD / "library/shelf.py"
    second = CASES / "library/shelf.py"
    return {
        "inventory": inventory(),
        "shelf": [
            {"version": "0.1.0", "protocol": digest(OLD / "offline-0.1.0.zh-CN.md"),
             "program": digest(first), **library(first, historical=True)},
            {"version": "0.1.1", "protocol": digest(ROOT / "docs/protocol/offline.zh-CN.md"),
             "program": digest(second), **library(second)},
        ],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="Update the public observations after review")
    args = parser.parse_args()
    report = results()
    if args.write:
        SITE.write_bytes((json.dumps(report, indent=2) + "\n").encode())
    require(report == json.loads(SITE.read_text(encoding="utf8")), "Published observations differ from this run")
    print("All observations match the published data.")


if __name__ == "__main__":
    main()
