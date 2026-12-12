"""Create a portable SHA-256 inventory of regular files in a folder."""
import argparse
import hashlib
import json
import re
import stat
from pathlib import Path
from tempfile import NamedTemporaryFile


def describe(file: Path) -> dict:
    checksum = hashlib.sha256()
    with file.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            checksum.update(block)
    return {"bytes": file.stat().st_size, "sha256": checksum.hexdigest()}


def scan(folder: Path) -> dict:
    return {file.relative_to(folder).as_posix(): describe(file)
            for file in sorted(folder.rglob("*")) if file.is_file() and not file.is_symlink()}


def file_stamp(file: Path) -> list:
    info = file.stat()
    return [info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns]


def read_cache(path: Path, folder: Path) -> dict:
    try:
        cache = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError, RecursionError):
        return {}
    if (isinstance(cache, dict) and cache.get("version") == 1
            and cache.get("folder") == str(folder.resolve())
            and isinstance(cache.get("entries"), dict)):
        return cache["entries"]
    return {}


def scan_incremental(folder: Path, previous: dict) -> tuple:
    records = {}
    entries = {}
    for file in sorted(folder.rglob("*")):
        if file.is_symlink() or not file.is_file():
            continue
        name = file.relative_to(folder).as_posix()
        stamp = file_stamp(file)
        entry = previous.get(name)
        if (stamp[1] and isinstance(entry, dict) and entry.get("stamp") == stamp
                and isinstance(entry.get("sha256"), str)
                and re.fullmatch(r"[0-9a-f]{64}", entry["sha256"])):
            record = {"bytes": stamp[2], "sha256": entry["sha256"]}
        else:
            record = describe(file)
            if file_stamp(file) != stamp or record["bytes"] != stamp[2]:
                raise OSError(f"File changed while being read: {file}")
        records[name] = record
        entries[name] = {"stamp": stamp, "sha256": record["sha256"]}
    return records, entries


def write_atomic(path: Path, content: str):
    path = path.resolve()
    with NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent,
                            delete=False) as stream:
        temporary = Path(stream.name)
        try:
            with stream:
                stream.write(content)
            temporary.replace(path)
        finally:
            temporary.unlink(missing_ok=True)


def preview_write(path: Path) -> bool:
    try:
        if not path.parent.is_dir():
            print(f"Blocked: {path} (parent is missing or is not a directory)")
            return False
        try:
            mode = path.stat().st_mode
        except FileNotFoundError:
            print(f"Create: {path}")
            return True
    except OSError as error:
        print(f"Unknown: {path} ({error})")
        return True
    if stat.S_ISDIR(mode):
        print(f"Blocked: {path} (target is a directory)")
        return False
    if stat.S_ISREG(mode):
        print(f"Modify: {path}")
    else:
        print(f"Unknown: {path} (target is a special file)")
    return True


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("-o", "--output", type=Path, required=True)
    parser.add_argument("--cache", type=Path, help="Reuse file hashes from this cache file.")
    parser.add_argument("--preview", action="store_true", help="Show file changes without writing them.")
    args = parser.parse_args()
    folder = args.folder.resolve()
    output = args.output.resolve()
    if not args.folder.is_dir() or output.is_relative_to(folder):
        parser.error("Choose an existing input folder and an output file outside it.")
    cache = args.cache.resolve() if args.cache is not None else None
    if cache is not None and (cache == output or cache.is_relative_to(folder)):
        parser.error("Choose a separate cache file outside the input folder.")
    if args.preview:
        if cache is not None and not preview_write(cache):
            print(f"Skip: {output} (cache write is blocked)")
        else:
            preview_write(output)
        return
    if cache is None:
        records = scan(args.folder)
        args.output.write_text(json.dumps(records, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    else:
        records, entries = scan_incremental(args.folder, read_cache(cache, folder))
        write_atomic(cache, json.dumps({"version": 1, "folder": str(folder), "entries": entries},
                                       ensure_ascii=False) + "\n")
        write_atomic(args.output, json.dumps(records, ensure_ascii=False, indent=2) + "\n")
    print(f"Wrote {len(records)} entries to {args.output}")


if __name__ == "__main__":
    main()
