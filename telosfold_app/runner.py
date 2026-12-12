"""Generate a candidate, test it twice in isolation, and manage reversible file changes."""
from __future__ import annotations

from datetime import datetime, timezone
import os
from pathlib import Path
import secrets

from .agent import brief, invoke
from .catalog import digest, MODULES, choose
from .loader import custom_contracts
from .project import (apply_edits, difference, fingerprint, inside, read, save, snapshot, transfer, LIMIT)
from .verify import verify


def directory(root: Path) -> Path:
    home = Path(os.environ.get("TELOSFOLD_HOME", Path.home() / ".telosfold-state")).expanduser().resolve()
    if home.is_relative_to(root):
        raise ValueError("Store run history outside the target project.")
    project = fingerprint(os.path.normcase(str(root)).encode())[:20]
    return home / project


def manifest(files):
    return {name: fingerprint(text.encode()) for name, text in files.items()}


def resolve_protocols(root, idea, protocol=None):
    names = choose(idea, protocol)
    custom = {} if protocol else custom_contracts(root, idea)
    if custom and names == ("local",):
        names = ()
    return names, custom


def history(root: Path):
    return sorted(directory(root).glob("*/record.json"), reverse=True)


def inputs(root: Path):
    """Include unchanged files created by earlier runs, even before a git add."""
    owned = {}
    for path in history(root):
        record = read(path)
        if record["status"] == "applied":
            for name, digest_value in record.get("created", {}).items():
                owned.setdefault(name, digest_value)
    eligible = []
    for name, digest_value in owned.items():
        target = inside(root, name)
        if (target.is_file() and target.stat().st_size <= LIMIT
                and fingerprint(target.read_bytes()) == digest_value):
            eligible.append(name)
    return snapshot(root, eligible)


def lookup(root: Path, action: str, ident: str = ""):
    state = "applied" if action == "undo" else "review"
    for path in history(root):
        if ident and path.parent.name != ident:
            continue
        record = read(path)
        if record["status"] == state:
            return path, record
        if ident:
            break
    raise ValueError(f"No {state} run here for {action}.")


def apply_run(root: Path, ident: str = ""):
    path, record = lookup(root, "apply", ident)
    if record.get("custom") and manifest(custom_contracts(root, record["idea"])) != record["custom"]:
        raise ValueError("The custom protocol changed or was removed. Verify the current definition first.")
    if manifest(inputs(root)) != record["source"]:
        raise ValueError("Project inputs changed since verification. Rerun against the current project.")
    changes = read(path.parent / "changes.json")
    if fingerprint((path.parent / "changes.json").read_bytes()) != record["change_digest"]:
        raise ValueError("The verified proposal was edited. Reverify it before applying.")
    transfer(root, changes)
    record["status"] = "applied"
    save(path, record)
    return record


def undo_run(root: Path, ident: str = ""):
    path, record = lookup(root, "undo", ident)
    change_file = path.parent / "changes.json"
    if fingerprint(change_file.read_bytes()) != record["change_digest"]:
        raise ValueError("Backup changed. Refusing to overwrite your project.")
    transfer(root, read(change_file), reverse=True)
    record["status"] = "undone"
    save(path, record)
    return record


def install(root: Path, idea: str, *, protocol=None, model=None, checks=(), attempts=2, timeout=600,
            preview=False, generate=invoke, evaluate=verify, notify=print):
    names, custom = resolve_protocols(root, idea, protocol)
    original = inputs(root)
    run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ-") + secrets.token_hex(3)
    home = directory(root) / run_id
    home.mkdir(parents=True, exist_ok=False, mode=0o700)
    path = home / "record.json"
    record = {
        "version": 1, "id": run_id, "idea": idea, "module": "+".join([*names, *custom]),
        "protocols": [{"name": k, "version": MODULES[k][1], "sha256": digest(k)} for k in names],
        "custom": manifest(custom),
        "telosfold_sha256": digest("telosfold"), "model_requested": model,
        "source": manifest(original), "checks": list(checks), "attempts": [], "status": "preparing",
    }
    save(path, record)
    if custom:
        save(home / "custom.json", custom)
    title = " + ".join([*(MODULES[k][0] for k in names), *custom])
    notify(f"{title} · {len(original)} files · {run_id}")
    feedback = ""
    try:
        for number in range(1, attempts + 1):
            notify(f"[{number}/{attempts}] AI 正在适配 / implementing")
            folder = home / f"attempt-{number}"
            info = {"attempt": number}
            record["attempts"].append(info)
            reply = generate(folder, brief(idea, names, original, feedback, custom=custom), model, timeout)
            folder.mkdir(exist_ok=True)
            info["reply"] = {k: v for k, v in reply.items() if k != "edits"}
            if reply["status"] == "blocked":
                record["status"] = "blocked"
                save(path, record)
                return record
            try:
                candidate = apply_edits(original, reply["edits"])
                changes = {k: {"before": original.get(k), "after": v} for k, v in candidate.items()
                           if v != original.get(k)}
                patch = difference(original, candidate)
                (folder / "changes.diff").write_bytes(patch.encode())
                notify(f"[{number}/{attempts}] 原版对照与改后复验 / testing before and after")
                proof = evaluate(original, candidate, folder, checks=checks,
                                 already=reply["status"] == "already_present")
                save(folder / "checks.json", proof)
                info["checks"] = {k: [{x: v for x, v in r.items() if x != "tail"} for r in proof[k]]
                                  for k in ("before", "after")}
                if not proof["passed"]:
                    error = proof["reason"] + "\n"
                    if not any(r["failed_test"] for r in proof["before"]):
                        error += "\n".join("Original: " + r["tail"][-600:] for r in proof["before"])
                    for case in proof["after"]:
                        if not case["passed"]:
                            error += case["command"] + "\n" + case["tail"] + "\n"
                    raise ValueError(error)
            except ValueError as exc:
                info["failure"] = str(exc)
                feedback = ("Previous diff excerpt:\n" + (folder / "changes.diff").read_text(encoding="utf8")[-2900:]
                            if (folder / "changes.diff").exists() else "")
                feedback += "\nChecks:\n" + str(exc)
                record["status"] = "failed"
                save(path, record)
                continue
            record["changed"] = sorted(changes)
            record["created"] = manifest({k: candidate[k] for k in changes if k not in original})
            record["status"] = "review"
            save(home / "changes.json", changes)
            record["change_digest"] = fingerprint((home / "changes.json").read_bytes())
            (home / "changes.diff").write_bytes(patch.encode())
            save(path, record)
            return record if preview else apply_run(root, run_id)
        return record
    except (RuntimeError, OSError, ValueError, KeyboardInterrupt) as exc:
        if record["status"] != "review":
            record["status"] = "interrupted"
        record["error"] = str(exc)
        save(path, record)
        raise
