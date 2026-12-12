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
OFFLINE_ERRORS = {errno.ENOENT, errno.ENOTDIR, errno.ENETDOWN, errno.ENETUNREACH,
                  errno.EHOSTUNREACH, errno.ETIMEDOUT, errno.ESTALE}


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
            with stream:
                stream.write(data)
                stream.flush()
                os.fsync(stream.fileno())
            temporary.replace(path)
        finally:
            temporary.unlink(missing_ok=True)


def load_state(shelf):
    raw = local_bytes(shelf / STATE)
    if raw is None:
        return {"cached": None, "latest": None, "pending": None}
    checksum, _, payload = raw.partition(b"\n")
    if checksum != hashlib.sha256(payload).hexdigest().encode("ascii"):
        raise ValueError("Shelf state checksum failed")
    return json.loads(payload)


def save_state(shelf, state):
    payload = json.dumps(state, ensure_ascii=True).encode("ascii")
    checksum = hashlib.sha256(payload).hexdigest().encode("ascii")
    atomic_write(shelf / STATE, checksum + b"\n" + payload)


def before_bytes(entry):
    return None if entry is None else base64.b64decode(entry)


def matches(data, digest):
    return data is not None and hashlib.sha256(data).hexdigest() == digest


def sync(share, shelf):
    manifest = {"source": str(share.resolve()), "items": index(share)}
    shelf.mkdir(exist_ok=True)
    state = load_state(shelf)
    if state["latest"] and state["latest"].get("undoing"):
        raise ValueError("Finish the interrupted undo first")
    operation = state["pending"]
    if operation is None:
        operation = {"manifest": manifest, "previous": state["cached"], "entries": {}}
        state["pending"] = operation
        save_state(shelf, state)
    elif operation["manifest"] != manifest:
        raise ValueError("Source or index changed since the interrupted import")

    entries = operation["entries"]
    for name, digest in sorted(manifest["items"].items()):
        target = shelf / name
        current = local_bytes(target)
        if name in entries:
            if matches(current, digest):
                continue
            if current != before_bytes(entries[name]):
                raise ValueError(f"Local lesson changed during import: {name}")
        data = lesson(share, name, digest)
        if name not in entries:
            entries[name] = None if current is None else base64.b64encode(current).decode("ascii")
            save_state(shelf, state)
        if current != data:
            atomic_write(target, data)
        print("Imported", name, flush=True)

    state.update(cached=manifest, latest=operation, pending=None)
    save_state(shelf, state)


def undo(share, shelf):
    state = load_state(shelf)
    if state["pending"] is not None:
        raise ValueError("Finish the interrupted import first")
    operation = state["latest"]
    if operation is None:
        print("No import to undo")
        return
    manifest = operation["manifest"]
    if manifest["source"] != str(share.resolve()):
        raise ValueError("The latest import belongs to a different source")

    restore = []
    for name, entry in operation["entries"].items():
        digest = manifest["items"][name]
        before = before_bytes(entry)
        if matches(before, digest):
            continue
        target = shelf / name
        current = local_bytes(target)
        if operation.get("undoing") and current == before:
            continue
        if not matches(current, digest):
            raise ValueError(f"Local lesson changed since import: {name}")
        restore.append((target, before))

    operation["undoing"] = True
    save_state(shelf, state)
    for target, before in restore:
        if before is None:
            target.unlink()
        else:
            atomic_write(target, before)
    state.update(cached=operation["previous"], latest=None)
    save_state(shelf, state)
    print("Undid latest import")


def read_index(share, shelf):
    try:
        return index(share)
    except OSError as exc:
        if exc.errno not in OFFLINE_ERRORS and getattr(exc, "winerror", None) not in (53, 64, 67):
            raise
        manifest = load_state(shelf)["cached"]
        if manifest is None or manifest["source"] != str(share.resolve()):
            raise ValueError("No offline index for this source") from exc
        print("Using the last locally imported index", file=sys.stderr)
        return manifest["items"]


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
        undo(args.share, args.shelf)
    else:
        if not valid(args.name):
            p.error("Choose a lesson")
        checksum = read_index(args.share, args.shelf).get(args.name)
        if checksum is None:
            raise ValueError(f"Lesson not in source index: {args.name}")
        print(lesson(args.shelf, args.name, checksum).decode("utf8"), end="")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError) as exc:
        print(exc, file=sys.stderr)
        sys.exit(1)
