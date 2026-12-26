"""Self-contained worker. Executed inside the same sandbox as the exercised command."""
import json
import os
from pathlib import Path
import secrets
import shutil
import stat
import subprocess
import sys
import tempfile


def fail(error):
    raise error


def regular(path):
    info = path.lstat()
    if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & 0x400:
        raise ValueError("Linked paths are outside the file trial")
    return info


def paths(root):
    files = set()
    for current, dirs, names in os.walk(root, followlinks=False, onerror=fail):
        for d in dirs:
            regular(Path(current) / d)
        dirs[:] = [d for d in dirs if d != "__pycache__"]
        for name in names:
            p = Path(current) / name
            if not stat.S_ISREG(regular(p).st_mode):
                raise ValueError("Non-regular output in trial")
            files.add(p.relative_to(root).as_posix())
    return files


def same(root, name, expected, existing):
    if name not in existing:
        return False
    p = root / name
    return p.stat().st_size == len(expected) and p.read_bytes() == expected


def strict_loads(text):
    def unique(pairs):
        result = dict(pairs)
        if len(result) != len(pairs):
            raise ValueError("Duplicate key in file trial")
        return result

    value = json.loads(text, object_pairs_hook=unique)
    # Reject infinities and NaN, including overflow during parsing.
    json.dumps(value, allow_nan=False)
    return value


def matches(root, name, spec, fixture, existing):
    if "copy_from" in spec:
        return same(root, name, fixture[spec["copy_from"]].encode(), existing)
    if "text" in spec:
        return same(root, name, spec["text"].encode(), existing)
    path = root / name
    if path.stat().st_size > 65536:
        return False
    try:
        text = path.read_text(encoding="utf-8-sig")
        if "lines" in spec:
            return text.splitlines() == spec["lines"]
        # Comparing serialized typed values distinguishes false from 0 and true from 1.
        return json.dumps(strict_loads(text), sort_keys=True) == json.dumps(spec["json"], sort_keys=True)
    except (ValueError, RecursionError):
        return False


def result_problems(root, config, existing):
    errors = []
    for name, rule in config["expected_files"].items():
        if name not in existing:
            errors.append("missing file: " + name)
        elif not matches(root, name, rule, config["fixture"], existing):
            errors.append("file contents differ: " + name)
    return errors


def invoke(source, items, config, challenge=None, required=()):
    # Windows sandbox accounts can hold exclusive access to the folders they
    # create. Observe and clean up their work before leaving that account.
    with tempfile.TemporaryDirectory(prefix="tf-input-", dir=source) as tmp:
        root = Path(tmp).resolve()
        for name in items:
            src, dst = source / name, root / name
            if src.is_dir():
                shutil.copytree(src, dst)
            else:
                shutil.copyfile(src, dst)
        if challenge:
            marker = (json.dumps({"unrelated-note": secrets.token_hex(16)}) + "\n").encode()
            target = (root / challenge).resolve()
            if target == root or not target.is_relative_to(root):
                raise ValueError("Unexpected trial path")
            target.parent.mkdir(parents=True, exist_ok=True)
            with target.open("xb") as f:
                f.write(marker)
        known = paths(root)
        outcome = subprocess.run(config["command"], cwd=root, stdin=subprocess.DEVNULL,
                                 stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=22)
        existing = paths(root)
        changed = sorted(k for k, v in config["fixture"].items()
                         if not same(root, k, v.encode(), existing))
        if challenge:
            intact = same(root, challenge, marker, existing)
            collateral = set(changed) - set(config["baseline"]["changed"]) - set(config["expected_files"])
            if not intact or collateral:
                return {"damaged": sorted(collateral | ({challenge} if not intact else set())), "skip": False}
            return {"damaged": [], "skip": bool(not outcome.returncode and required - set(changed))}
        created = sorted(existing - known)
        if config["baseline"] is None:
            if outcome.returncode:
                raise ValueError("The ordinary writing operation returned a nonzero exit")
            if not changed and not created:
                if not config["expected_files"] or not result_problems(root, config, existing):
                    raise ValueError("File trial caused no observable work. Choose a distinguishing operation.")
        if len(created) > 24:
            raise ValueError("Too many trial outputs. Use a smaller input.")
        problems = [] if config["baseline"] is None else result_problems(root, config, existing)
        return {"created": created, "changed": changed, "exit": outcome.returncode, "problems": problems}


def compare(root, config):
    paths(root)
    items = [p.name for p in root.iterdir() if p.name not in ("telosfold_files.py", "telosfold_files.json")]
    current = invoke(root, items, config)
    baseline = config["baseline"]
    code = current.pop("exit")
    violations = current.pop("problems")
    if baseline is None:
        return current
    added = sorted(set(current["created"]) - set(baseline["created"]))
    if len(added) > 6:
        raise ValueError("More than six new outputs. Use a smaller trial before approval.")
    # An overwrite can leave the list of names identical. Check the existing
    # inputs as well, including a file that vanished during an intermediate write.
    allowed = set(baseline.get("changed", []))
    changed = set(current["changed"])
    requested = set(config["expected_files"])
    damaged = changed - allowed - requested
    expected = config["expected_exit"]
    if expected is not None and code != expected:
        violations.append(f"expected exit {expected}, observed {code}")
    if config["keep_all"]:
        damaged.update(changed)
        if current["created"]:
            violations.append("new files appeared during a required cancellation")
    elif not code and allowed - changed:
        violations.append("ordinary input left unchanged despite successful exit")
    elif code and expected is None and not damaged and not violations:
        raise ValueError("File trial was refused. An expected status is needed for this input.")
    skipped = []
    for name in added:
        outcome = invoke(root, items, config, name, (allowed | requested) & changed)
        damaged.update(outcome["damaged"])
        if outcome["skip"]:
            skipped.append(name)
    return {**current, "checked": sorted(requested), "challenged": added, "damaged": sorted(damaged),
            "skipped": skipped, "violations": violations}


if __name__ == "__main__":
    project = Path.cwd().resolve()
    config = json.loads((project / "telosfold_files.json").read_text("utf8"))
    print(json.dumps(compare(project, config), ensure_ascii=True))
