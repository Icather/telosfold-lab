"""A one-file intervention check for deterministic, resettable workflows.

Run 'python telosfold.py' for a local example. See README.md for the contract.
"""

from __future__ import annotations

import argparse
from dataclasses import asdict, dataclass
import json
import math
from pathlib import Path
import subprocess
import sys
from typing import Any, Callable, Mapping


def _check_type(value: Any) -> None:
    if isinstance(value, dict):
        if any(not isinstance(k, str) for k in value):
            raise TypeError("Use string keys for JSON objects.")
        for subvalue in value.values():
            _check_type(subvalue)
    elif isinstance(value, list):
        for element in value:
            _check_type(element)
    elif value is not None and type(value) not in (int, float, str, bool):
        raise TypeError("Use JSON values. Convert custom objects inside observe().")


def _json(value: Any, *, sort_keys: bool = True) -> str:
    """Compare JSON structurally but preserve input ordering for the workflow."""
    _check_type(value)
    return json.dumps(value, sort_keys=sort_keys, ensure_ascii=False, allow_nan=False)


@dataclass(frozen=True)
class Result:
    """Only the selected observation is recorded. Input payloads stay with the caller."""

    member: str
    status: str
    expected: tuple[Any, Any]
    observations: tuple[Any, Any, Any, Any]

    @property
    def passed(self) -> bool:
        return self.status == "observed"

    def require(self) -> None:
        """Fail a test or CI step when the predicted difference is missing."""
        if not self.passed:
            raise AssertionError(f"{self.member}: {self.status} (order A, B, B, A)")

    def as_dict(self) -> dict:
        return {"version": 1, "order": "ABBA", **asdict(self)}


def probe(
    run: Callable[[dict], Any],
    *,
    inputs: Mapping[str, Any],
    member: str,
    replace_with: Any,
    observe: Callable[[Any], Any],
    expect: tuple[Any, Any],
) -> Result:
    """Repeat A (original) and B (one contribution replaced) in ABBA order.

    run receives a fresh dict each time. Reset other state inside run and keep
    randomness fixed. observe should read an independently checkable consequence.
    Exceptions propagate: a failed execution cannot count as a successful test.
    """
    if not isinstance(member, str) or not member or member not in inputs:
        raise ValueError("member must name an existing contribution.")
    if not isinstance(expect, (tuple, list)) or len(expect) != 2:
        raise ValueError("expect must contain the two predicted observations.")
    original = dict(inputs)
    a = _json(original, sort_keys=False)
    b = _json({**original, member: replace_with}, sort_keys=False)
    predicted = tuple(_json(value) for value in expect)
    if _json(original[member]) == _json(replace_with):
        raise ValueError("Choose a replacement that changes the contribution.")
    if predicted[0] == predicted[1]:
        raise ValueError("Choose an observation that should differ, such as who took over.")

    # Snapshot immediately, even when the application reuses a mutable output.
    values = tuple(_json(observe(run(json.loads(payload)))) for payload in (a, b, b, a))
    if values[0] != values[3] or values[1] != values[2]:
        status = "unstable"
    elif values[0] != predicted[0]:
        status = "baseline_mismatch"
    elif values[0] == values[1]:
        status = "unchanged"
    elif values[1] != predicted[1]:
        status = "unexpected"
    else:
        status = "observed"
    return Result(member, status, tuple(map(json.loads, predicted)), tuple(map(json.loads, values)))


def demo() -> list[Result]:
    """An editor can release a draft or return it. A replay always releases it."""
    def editor(messages):
        released = messages["reviewer"] == "approved" and messages["author"] == "ready"
        return {"queue": "published" if released else "drafts"}

    def replay(messages):
        return {"queue": "published"}

    options = dict(
        inputs={"author": "ready", "reviewer": "approved"},
        member="reviewer",
        replace_with="revise",
        observe=lambda result: result["queue"],
        expect=("published", "drafts"),
    )
    return [probe(editor, **options), probe(replay, **options)]


def _parse(data: bytes) -> Any:
    def unique(pairs):
        result = dict(pairs)
        if len(result) != len(pairs):
            raise ValueError("Duplicate JSON key")
        return result

    result = json.loads(data.decode("utf-8-sig"), object_pairs_hook=unique)
    _json(result)  # Also reject non-finite numbers, including in unobserved fields.
    return result


def check_command(case: dict, command: list[str], timeout: float = 30) -> Result:
    """Run a trusted command four times via UTF-8 JSON stdin/stdout, without a shell."""
    fields = {"inputs", "member", "replace_with", "observe", "expect"}
    if not isinstance(case, dict) or set(case) != fields or not isinstance(case["inputs"], dict):
        raise ValueError("Expected inputs (object), member, replace_with, observe and expect")
    if not command or not math.isfinite(timeout) or timeout <= 0:
        raise ValueError("Provide a command and a positive, finite timeout")
    path = case["observe"]
    if not isinstance(path, list) or not all(
        isinstance(key, str) or (type(key) is int and key >= 0) for key in path
    ):
        raise ValueError("observe must be a list of keys or nonnegative array indices")

    def run(messages):
        completed = subprocess.run(
            command, input=(_json(messages, sort_keys=False) + "\n").encode("utf-8"),
            stdout=subprocess.PIPE, timeout=timeout,
        )
        if completed.returncode:
            raise ValueError(f"Workflow exited with code {completed.returncode}")
        return _parse(completed.stdout)

    def observe(output):
        for key in path:
            if isinstance(key, str) and isinstance(output, dict) and key in output:
                output = output[key]
            elif type(key) is int and isinstance(output, list) and key < len(output):
                output = output[key]
            else:
                raise ValueError("observe path did not resolve on the workflow output")
        return output

    return probe(run, **{**case, "observe": observe})


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description="Change one contribution and check the outcome.")
    parser.add_argument("--json", action="store_true", help="Print machine-readable observations.")
    check = parser.add_subparsers(dest="action").add_parser(
        "check", help="Run a JSON workflow", usage="%(prog)s [--json] CASE -- COMMAND [ARG ...]"
    )
    check.add_argument("case", type=Path, help="Path to a JSON case")
    check.add_argument("--timeout", type=float, default=30, help="Seconds per call (default 30)")
    check.add_argument("--json", action="store_true", default=argparse.SUPPRESS)
    split = argv.index("--") if "--" in argv else len(argv)
    flags = parser.parse_args(argv[:split])
    if flags.action == "check":
        if not argv[split+1:]:
            check.error("Use -- followed by your trusted command")
        try:
            result = check_command(_parse(flags.case.read_bytes()), argv[split+1:], flags.timeout)
        except subprocess.TimeoutExpired:
            check.error("Workflow timed out")
        except (OSError, ValueError, TypeError) as exc:
            check.error(str(exc))
        if flags.json:
            print(json.dumps(result.as_dict(), indent=2))
        else:
            print(f"{result.member}: {result.status}  ABBA {json.dumps(result.observations)}")
        return 0 if result.passed else 1
    if split < len(argv):
        parser.error("Use check CASE before -- COMMAND")
    examples = dict(zip(("editor", "replay"), demo()))
    if flags.json:
        print(json.dumps({name: r.as_dict() for name, r in examples.items()}, indent=2))
    else:
        for name, r in examples.items():
            print(f"{name:8} {r.observations[0]} -> {r.observations[1]}  [{r.status}]")
    examples["editor"].require()
    if examples["replay"].status != "unchanged":
        raise AssertionError("The replay control should ignore the reviewer.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
