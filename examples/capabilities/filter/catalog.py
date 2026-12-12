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


def scan(folder: Path, suffixes: frozenset[str] = frozenset()) -> dict:
    return {file.relative_to(folder).as_posix(): describe(file)
            for file in sorted(folder.rglob("*"))
            if (not suffixes or file.suffix.casefold() in suffixes)
            and file.is_file() and not file.is_symlink()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("-o", "--output", type=Path, required=True)
    parser.add_argument("--suffix", nargs="+", action="extend", default=[],
                        help="Include files with any of these final suffixes (e.g. txt .md).")
    args = parser.parse_args()
    if not args.folder.is_dir() or args.output.resolve().is_relative_to(args.folder.resolve()):
        parser.error("Choose an existing input folder and an output file outside it.")
    suffixes = frozenset(
        (suffix if suffix.startswith(".") else "." + suffix).casefold()
        for suffix in args.suffix
    )
    records = scan(args.folder, suffixes)
    args.output.write_text(json.dumps(records, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {len(records)} entries to {args.output}")


if __name__ == "__main__":
    main()
