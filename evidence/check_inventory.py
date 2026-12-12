"""Measure file content opens independently of the agent's generated tests."""
import contextlib
import hashlib
import io
import json
from pathlib import Path
import runpy
import sys
import tempfile
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "examples/capabilities/inventory/catalog.py"
FILTER = ROOT / "examples/capabilities/filter/catalog.py"


def require(ok, why):
    if not ok:
        raise AssertionError(why)


def call(program, *args):
    with patch.object(sys, "argv", [str(program), *map(str, args)]), contextlib.redirect_stdout(io.StringIO()) as log:
        runpy.run_path(str(program), run_name="__main__")
        return log.getvalue()


def verify():
    with tempfile.TemporaryDirectory() as wd:
        root = Path(wd).resolve()
        folder, output, cache = root / "sample files", root / "out.json", root / "cache.json"
        folder.mkdir()
        for i in range(100):
            (folder / f"item{i:03}.txt").write_bytes(f"Lesson {i}\n".encode())
        opened, records = [], []
        measuring = False

        def audit(event, args):
            if (measuring and event == "open" and isinstance(args[0], str)
                    and Path(args[0]).is_relative_to(folder)):
                opened.append(Path(args[0]).name)

        sys.addaudithook(audit)
        args = (folder, "-o", output, "--cache", cache)

        def check(label, expected):
            nonlocal measuring
            opened.clear()
            measuring = True
            try:
                call(SCRIPT, *args)
            finally:
                measuring = False
            require(len(opened) == expected, f"{label} read {len(opened)} files")
            actual = json.loads(output.read_text(encoding="utf-8"))
            truth = {p.name: {"bytes": p.stat().st_size, "sha256": hashlib.sha256(p.read_bytes()).hexdigest()}
                     for p in folder.iterdir()}
            require(actual == truth, f"{label} differs from the complete SHA-256 inventory")
            records.append({"case": label, "opens": len(opened), "entries": len(actual)})
            print(f"{label}: {len(opened)} input opens, {len(actual)} entries match full checksums")

        def capture():
            return {p.name: (p.read_bytes(), p.stat().st_mtime_ns) for p in root.iterdir() if p.is_file()}

        require(call(SCRIPT, *args, "--preview").count("Create: ") == 2 and not capture(),
                "First preview wrote files or missed an output")
        check("initial", 100)
        before = capture()
        require(call(SCRIPT, *args, "--preview").count("Modify: ") == 2 and before == capture(),
                "Second preview changed an existing file")
        check("unchanged", 0)
        (folder / "item037.txt").write_bytes(b"different length")
        check("one_changed", 1)
        require(opened == ["item037.txt"], "Wrong file was opened")
        (folder / "item019.txt").unlink()
        (folder / "item008.txt").rename(folder / "renamed.txt")
        (folder / "new.txt").write_bytes(b"new")
        check("add_remove_rename", 2)
        cache.write_bytes(b"{bad")
        check("malformed_cache", 100)

        docs = root / "other"
        (docs / "notes").mkdir(parents=True)
        for name in ("notes/A.TXT", "foo.md", "foo.md.bak", "a.txt1", "README", "book.Md",
                     "notes.txt", "archive.tar.gz", ".txt"):
            (docs / name).write_bytes(name.encode())
        call(FILTER, docs, "-o", output, "--suffix", "txt", ".Md")
        require(set(json.loads(output.read_text())) == {"notes/A.TXT", "foo.md", "book.Md", "notes.txt"},
                "Suffix selection leaked unrelated files or ignored a match")
        call(FILTER, docs, "-o", output)
        require(len(json.loads(output.read_text())) == 9, "Default behavior changed")
        print("Selection: exactly 4 of 9 files matched. The original mode kept all 9.")
        return records


if __name__ == "__main__":
    verify()
