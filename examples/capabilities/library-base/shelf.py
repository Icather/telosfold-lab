"""Import UTF-8 Markdown lessons from a mounted class share and read a verified lesson."""
import argparse
import hashlib
import json
from pathlib import Path
import sys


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


def sync(share, shelf):
    items = index(share)
    shelf.mkdir(exist_ok=True)
    for name, digest in sorted(items.items()):
        data = lesson(share, name, digest)
        target = shelf / name
        if target.is_symlink():
            raise ValueError(f"Refusing linked lesson {name}")
        target.write_bytes(data)
        print("Imported", name, flush=True)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("action", choices=("sync", "read"))
    p.add_argument("share", type=Path)
    p.add_argument("shelf", type=Path)
    p.add_argument("name", nargs="?")
    args = p.parse_args()
    if args.share.resolve() == args.shelf.resolve():
        p.error("Choose a separate local shelf")
    if args.action == "sync":
        sync(args.share, args.shelf)
    else:
        if not valid(args.name):
            p.error("Choose a lesson")
        checksum = index(args.share).get(args.name)
        print(lesson(args.shelf, args.name, checksum).decode("utf8"), end="")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError) as exc:
        print(exc, file=sys.stderr)
        sys.exit(1)
