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


def build(directory: Path) -> Path:
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / "telosfold-kit.zip"
    with ZipFile(path, "w") as kit:
        for name in FILES:
            # Fixed metadata and uncompressed text give the same bytes on all platforms.
            entry = ZipInfo("telosfold-kit/" + name, (1980, 1, 1, 0, 0, 0))
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            kit.writestr(entry, (ROOT / name).read_bytes())
    return path


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "dist")
    target = build(parser.parse_args().output)
    print(sha256(target.read_bytes()).hexdigest(), "", target.name)
