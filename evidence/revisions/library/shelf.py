"""Import UTF-8 Markdown lessons from a mounted class share and read a verified lesson."""
import argparse
import base64
import errno
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile


def valid(name):
    return (isinstance(name, str) and name.endswith(".md") and not name.startswith(".")
            and all(c.isalnum() or c in "_.- " for c in name))


def index(share):
    items = json.loads((share / "index.json").read_text(encoding="utf8"))
    if not isinstance(items, dict) or not items or not all(valid(k) for k in items):
        raise ValueError("Invalid lesson index")
    return items


def lesson(folder, name, digest):
    path = folder / name
    if path.is_symlink():
        raise ValueError(f"Refusing linked lesson {name}")
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != digest:
        raise ValueError(f"Check failed for {name}")
    return data


STATE = ".shelf-state.json"
OFFLINE_ERRORS = {errno.ENOENT, errno.EIO, errno.ENETDOWN, errno.ENETUNREACH,
                  errno.EHOSTUNREACH, errno.ETIMEDOUT, errno.ECONNRESET}


def local_bytes(path):
    if path.is_symlink():
        raise ValueError(f"Refusing linked file {path.name}")
    try:
        return path.read_bytes()
    except FileNotFoundError:
        return None


def atomic_write(path, data):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as stream:
        temporary = Path(stream.name)
    try:
        temporary.write_bytes(data)
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def load_state(shelf):
    data = local_bytes(shelf / STATE)
    return json.loads(data) if data is not None else {}


def save_state(shelf, state):
    atomic_write(shelf / STATE, json.dumps(state).encode("utf8"))


def prior_bytes(encoded):
    return None if encoded is None else base64.b64decode(encoded, validate=True)


def matches(data, digest):
    return data is not None and hashlib.sha256(data).hexdigest() == digest


def sync(share, shelf):
    items = index(share)
    shelf.mkdir(exist_ok=True)
    state = load_state(shelf)
    if state.get("undoing"):
        raise ValueError("Finish the interrupted undo first")
    source = str(share.resolve())
    pending = state.get("pending")
    if pending is None:
        pending = {"source": source, "items": items, "before": {}}
        state["pending"] = pending
        save_state(shelf, state)
    elif pending["source"] != source or pending["items"] != items:
        raise ValueError("Shared folder or index changed since the interrupted import")

    before = pending["before"]
    if before.keys() - items.keys():
        raise ValueError("Invalid import checkpoint")
    for name, digest in sorted(items.items()):
        target = shelf / name
        current = local_bytes(target)
        if name in before:
            if matches(current, digest):
                print("Reused", name, flush=True)
                continue
            if current != prior_bytes(before[name]):
                raise ValueError(f"Local lesson changed during import: {name}")
        data = lesson(share, name, digest)
        if name not in before:
            before[name] = None if current is None else base64.b64encode(current).decode("ascii")
            save_state(shelf, state)
        if current != data:
            atomic_write(target, data)
        print("Imported", name, flush=True)

    changes = {name: previous for name, previous in before.items()
               if not matches(prior_bytes(previous), items[name])}
    if changes or state.get("items") != items:
        state["last"] = {"items": state.get("items"), "before": changes}
    state["items"] = items
    del state["pending"]
    save_state(shelf, state)


def undo(shelf):
    state = load_state(shelf)
    if state.get("pending"):
        raise ValueError("Finish the interrupted import before undoing")
    last = state.get("last")
    if last is None:
        print("No completed import to undo")
        return
    restore = {}
    for name, encoded in last["before"].items():
        if not valid(name):
            raise ValueError("Invalid undo record")
        target = shelf / name
        current = local_bytes(target)
        previous = prior_bytes(encoded)
        if state.get("undoing") and current == previous:
            continue
        if not matches(current, state["items"][name]):
            raise ValueError(f"Local lesson changed after import: {name}")
        restore[target] = previous

    state["undoing"] = True
    save_state(shelf, state)
    for target, previous in restore.items():
        if previous is None:
            target.unlink()
        else:
            atomic_write(target, previous)
    state["items"] = last["items"]
    del state["last"]
    del state["undoing"]
    save_state(shelf, state)
    print("Undid the last import")


def read(share, shelf, name):
    try:
        items = index(share)
    except OSError as exc:
        if exc.errno not in OFFLINE_ERRORS and getattr(exc, "winerror", None) not in (53, 64, 67, 1231, 1232):
            raise
        items = load_state(shelf).get("items")
        if items is None:
            raise ValueError("Share unavailable and no completed local import") from exc
        print("Share unavailable; using the last completed local index", file=sys.stderr)
    print(lesson(shelf, name, items.get(name)).decode("utf8"), end="")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("action", choices=("sync", "read", "undo"))
    p.add_argument("share", type=Path)
    p.add_argument("shelf", type=Path)
    p.add_argument("name", nargs="?")
    args = p.parse_args()
    if args.share.resolve() == args.shelf.resolve():
        p.error("Choose a separate local shelf")
    if args.action == "sync":
        sync(args.share, args.shelf)
    elif args.action == "undo":
        undo(args.shelf)
    else:
        if not valid(args.name):
            p.error("Choose a lesson")
        read(args.share, args.shelf, args.name)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError) as exc:
        print(exc, file=sys.stderr)
        sys.exit(1)
