"""Build a reproducible starter kit from an explicit list of original files."""
import argparse
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile, ZipInfo


ROOT = Path(__file__).resolve().parent
FILES = (
    "START.md",
    "LICENSE",
    "telosfold.py",
    "docs/protocol/swarm.md",
    "docs/protocol/swarm.zh-CN.md",
    "examples/__init__.py",
    "examples/review.json",
    "examples/editor.cjs",
    "examples/word_count.py",
)
ARCHIVE_NAME = "telosfold-kit.zip"


def archive_entries():
    for name in FILES:
        yield ROOT / name, "telosfold-kit/" + name


def preview(directory: Path) -> None:
    target = directory / ARCHIVE_NAME
    for parent in target.parents:
        if parent.is_dir():
            break
        if parent.exists() or parent.is_symlink():
            raise OSError(f"Output directory is blocked by {parent}")
    if target.exists() and not target.is_file():
        raise OSError(f"Archive target is not a regular file: {target}")

    entries = []
    for source, member in archive_entries():
        source.read_bytes()
        entries.append(member)

    action = "overwrite" if target.is_file() else "create"
    print(f"Would {action} {target}")
    for member in entries:
        print(member)


def build(directory: Path) -> Path:
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / ARCHIVE_NAME
    with ZipFile(path, "w") as kit:
        for source, member in archive_entries():
            # Fixed metadata and uncompressed text give the same bytes on all platforms.
            entry = ZipInfo(member, (1980, 1, 1, 0, 0, 0))
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            kit.writestr(entry, source.read_bytes())
    return path


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "dist")
    parser.add_argument("--preview", action="store_true", help="List archive entries without writing the ZIP.")
    args = parser.parse_args()
    if args.preview:
        try:
            preview(args.output)
        except OSError as exc:
            parser.error(str(exc))
    else:
        target = build(args.output)
        print(sha256(target.read_bytes()).hexdigest(), "", target.name)
