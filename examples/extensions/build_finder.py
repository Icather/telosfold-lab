"""Package the optional, local-only duplicate finder and its original definition."""
from hashlib import sha256
from pathlib import Path

from build_app import archive, ROOT

HERE = Path(__file__).resolve().parent
ENTRY = b"""import sys
if sys.argv[1:] in ([], ["--zh"], ["--en"]):
    from desktop import main
else:
    from catalog import main
main()
"""


def build(out: Path):
    protocol = (HERE / "去重.md").read_bytes()
    app = archive(out / "telosfold-finder.pyz", {
        "catalog.py": (HERE / "finder/catalog.py").read_bytes(),
        "desktop.py": (HERE / "finder/desktop.py").read_bytes(),
        "LICENSE": (ROOT / "LICENSE").read_bytes(),
        "dedup.md": protocol,
        "__main__.py": ENTRY,
    })
    definition = out / "dedup.md"
    definition.write_bytes(protocol)
    return app, definition


if __name__ == "__main__":
    for file in build(ROOT / "dist"):
        print(sha256(file.read_bytes()).hexdigest(), file.name)
