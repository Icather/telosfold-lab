"""Independent black-box checks for the lesson shelf. Operates on temporary files only."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

SCRIPT = Path(__file__).resolve().parents[1] / "examples/capabilities/library/shelf.py"
STOP = """
from pathlib import Path
import os, runpy, sys
entry, share, local = sys.argv[1:]
def observe(event, args):
    if event == 'open' and isinstance(args[0], str) and Path(args[0]) == Path(share) / '03.md':
        os._exit(86)
sys.addaudithook(observe)
sys.argv = [entry, 'sync', share, local]
runpy.run_path(entry, run_name='__main__')
"""


def check(entry=SCRIPT, *, historical=False):
    def require(ok, why):
        if not ok:
            raise AssertionError(why)

    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp).resolve()
        source, local = root / "class-a", root / "shelf"
        other, fresh = root / "class-b", root / "clean"
        source.mkdir()
        toc = source / "index.json"

        def publish(items):
            for name, data in items.items():
                (source / name).write_bytes(data)
            toc.write_text(json.dumps({k: hashlib.sha256(v).hexdigest() for k, v in items.items()}),
                           encoding="utf-8")

        def cli(action, *args, share=source, shelf=local, expect=True):
            res = subprocess.run([sys.executable, "-B", entry, action, share, shelf, *args],
                                 capture_output=True, timeout=15)
            require((res.returncode == 0) == expect,
                    f"{action} {share.name} {args} exit={res.returncode}: {res.stderr[-300:]!r}")
            return res

        def files():
            return {file.name: file.read_bytes() for file in local.glob("*.md")}

        old = {"01.md": b"first edition"}
        updated = {f"{i:02}.md": f"Lesson {i}".encode() for i in range(1, 5)}
        publish(old)
        cli("sync")
        publish(updated)
        cli("sync", shelf=fresh)
        killed = subprocess.run([sys.executable, "-B", "-c", STOP, entry, source, local],
                                capture_output=True, timeout=15)
        require(killed.returncode == 86, "Artificial interruption did not fire")
        require(files() == {k: updated[k] for k in ("01.md", "02.md")}, "Expected two completed lessons")
        publish({**updated, "01.md": b"another edition"})
        cli("sync", expect=False)
        publish(updated)
        for name in ("01.md", "02.md"):
            (source / name).unlink()
        cli("sync")
        require(files() == updated, "Resume produced an incomplete collection")
        require(all((fresh / key).read_bytes() == data for key, data in files().items()), "Clean run differs")
        print("Resume: hard stop after two lessons, changed index rejected, two unavailable inputs reused.")
        toc.rename(source / "index.unavailable")
        fallback = cli("read", "03.md")
        require(fallback.stdout == updated["03.md"] and fallback.stderr, "Unmarked or wrong offline result")
        cli("read", "03.md", shelf=root / "unprepared", expect=False)
        unrelated = local / "personal.md"
        unrelated.write_bytes(b"keep")
        (local / "04.md").write_bytes(b"user edit")
        cli("read", "04.md", expect=False)
        before = files()
        cli("undo", expect=False)
        require(files() == before, "Conflicting undo touched other lessons")
        (local / "04.md").write_bytes(updated["04.md"])
        print("Offline: known source available, missing setup and damaged files rejected.")
        cross_source = subprocess.run([sys.executable, "-B", entry, "read", other, local, "03.md"],
                                      capture_output=True, timeout=15)
        cli("undo")
        require(files() == {**old, "personal.md": b"keep"}, "Undo did not restore the exact earlier collection")
        require(cli("read", "01.md").stdout == old["01.md"], "Previous offline index not restored")
        again = files()
        subprocess.run([sys.executable, "-B", entry, "undo", source, local], capture_output=True, timeout=15)
        require(files() == again, "Repeated undo altered the restored shelf")
        print("Undo: user conflict blocked, old bytes and offline index restored, unrelated edit preserved.")
        if historical:
            require(cross_source.returncode == 0 and cross_source.stdout == updated["03.md"],
                    "The original false acceptance was not reproduced")
            print("Historical error reproduced: the second missing share returned the first share's lesson.")
        else:
            require(cross_source.returncode != 0 and updated["03.md"] not in cross_source.stdout,
                    "A different missing share returned the first share's offline lesson")
            print("Offline identity: a second missing share could not inherit the first share's lesson.")
        return {
            "prepared": {"exit": fallback.returncode, "lesson": fallback.stdout.decode("utf8")},
            "different": {"exit": cross_source.returncode, "lesson": cross_source.stdout.decode("utf8")},
            "resumed": 2, "total": len(updated), "conflict_preserved": True, "undo_restored": True,
        }


if __name__ == "__main__":
    check(Path(sys.argv[1]).resolve() if len(sys.argv) == 2 else SCRIPT)
