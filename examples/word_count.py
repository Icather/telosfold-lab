"""Two workers can return the right total while both read the same line.

Run from the repository root with python -m examples.word_count.
"""
from __future__ import annotations

from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import json
import subprocess
import sys

from telosfold import probe

LINES = ("sun rain sun", "rain sun sun")
WORKER = """
from collections import Counter
import json, sys
words = sys.stdin.buffer.read().decode('utf-8').split()
print(json.dumps(Counter(words)))
"""


def count(line: str) -> Counter:
    child = subprocess.run(
        [sys.executable, "-I", "-c", WORKER],
        input=line.encode("utf-8"), capture_output=True, check=True, timeout=15,
    )
    return Counter(json.loads(child.stdout))


def dispatch(jobs: dict, lines=LINES) -> dict:
    """Only the dispatcher decides which source line goes into each pipe."""
    sent = []
    with ThreadPoolExecutor(max_workers=2) as pool:
        pending = []
        for worker, line in jobs.items():
            if type(line) is not int or not 0 <= line < len(lines):
                raise ValueError("Unknown line index")
            pending.append(pool.submit(count, lines[line]))
            sent.append((worker, line))
        total = sum((task.result() for task in pending), Counter())
    exact_cover = sorted(line for _, line in sent) == list(range(len(lines)))
    correct = total == Counter(" ".join(lines).split())
    return {
        "total": dict(total),
        "sent": dict(sent),
        "correct": correct,
        "accept": exact_cover and correct,
    }


def compare():
    case = dict(
        inputs={"first": 0, "second": 1},
        member="second", replace_with=0, expect=(True, False),
    )
    counts_only = probe(dispatch, observe=lambda result: result["correct"], **case)
    with_coverage = probe(dispatch, observe=lambda result: result["accept"], **case)
    return counts_only, with_coverage


if __name__ == "__main__":
    original, checked = compare()
    print("Each line contains two 'sun' and one 'rain'.")
    print("A sends lines 0 + 1. B sends lines 0 + 0.")
    print("Totals only:    ", original.observations, original.status)
    print("Totals + source:", checked.observations, checked.status)
    if original.status != "unchanged":
        raise AssertionError("The misleading example should fool a totals-only test.")
    checked.require()
