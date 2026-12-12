"""A one-file intervention check for deterministic, resettable workflows.

Run 'python telosfold.py' for a local example. See README.md for the contract.
"""

from __future__ import annotations

import argparse
from dataclasses import asdict, dataclass
import json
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


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Try the two local review pipelines.")
    parser.add_argument("--json", action="store_true", help="Print machine-readable observations.")
    flags = parser.parse_args()
    examples = dict(zip(("editor", "replay"), demo()))
    if flags.json:
        print(json.dumps({name: r.as_dict() for name, r in examples.items()}, indent=2))
    else:
        for name, r in examples.items():
            print(f"{name:8} {r.observations[0]} -> {r.observations[1]}  [{r.status}]")
    examples["editor"].require()
    if examples["replay"].status != "unchanged":
        raise AssertionError("The replay control should ignore the reviewer.")
