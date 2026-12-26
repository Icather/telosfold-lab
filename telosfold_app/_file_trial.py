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
            if not same(root, challenge, marker, existing):
                return "damaged"
            return "skipped" if not outcome.returncode and required - set(changed) else "ok"
        if outcome.returncode:
            raise ValueError("The ordinary writing operation returned a nonzero exit")
        created = sorted(existing - known)
        if not changed and not created:
            raise ValueError("File trial caused no observable work. Choose an actual writing operation.")
        if len(created) > 24:
            raise ValueError("Too many trial outputs. Use a smaller input.")
        return {"created": created, "changed": changed}


def compare(root, config):
    paths(root)
    items = [p.name for p in root.iterdir() if p.name not in ("telosfold_files.py", "telosfold_files.json")]
    current = invoke(root, items, config)
    baseline = config["baseline"]
    if baseline is None:
        return current
    added = sorted(set(current["created"]) - set(baseline["created"]))
    if len(added) > 6:
        raise ValueError("More than six new outputs. Use a smaller trial before approval.")
    required = set(current["changed"]) & set(baseline.get("changed", []))
    outcomes = {name: invoke(root, items, config, name, required) for name in added}
    return {**current, "challenged": added,
            "damaged": [k for k, v in outcomes.items() if v == "damaged"],
            "skipped": [k for k, v in outcomes.items() if v == "skipped"]}


if __name__ == "__main__":
    project = Path.cwd().resolve()
    config = json.loads((project / "telosfold_files.json").read_text("utf8"))
    print(json.dumps(compare(project, config), ensure_ascii=True))
