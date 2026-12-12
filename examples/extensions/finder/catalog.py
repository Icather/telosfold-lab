"""Create a portable SHA-256 inventory of regular files in a folder."""
import argparse
import hashlib
import json
from pathlib import Path


def describe(file: Path) -> dict:
    checksum = hashlib.sha256()
    with file.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            checksum.update(block)
    return {"bytes": file.stat().st_size, "sha256": checksum.hexdigest()}


def scan(folder: Path) -> dict:
    return {file.relative_to(folder).as_posix(): describe(file)
            for file in sorted(folder.rglob("*")) if file.is_file() and not file.is_symlink()}


def deduplicate(records: dict) -> dict:
    representatives = {}
    grouped = {}
    for path, record in sorted(records.items()):
        identity = (record["bytes"], record["sha256"])
        if identity in representatives:
            representative = representatives[identity]
            grouped[representative].setdefault("duplicates", []).append(path)
        else:
            representatives[identity] = path
            grouped[path] = record.copy()
    return grouped


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("-o", "--output", type=Path, required=True)
    parser.add_argument("--deduplicate", action="store_true",
                        help="Group files with identical content and list their duplicate paths.")
    args = parser.parse_args()
    if not args.folder.is_dir() or args.output.resolve().is_relative_to(args.folder.resolve()):
        parser.error("Choose an existing input folder and an output file outside it.")
    records = scan(args.folder)
    if args.deduplicate:
        records = deduplicate(records)
    args.output.write_text(json.dumps(records, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {len(records)} entries to {args.output}")


if __name__ == "__main__":
    main()
