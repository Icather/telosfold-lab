"""Check draft selection and replay two pre-existing examples without a model."""
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
CASES = ROOT / "examples/capabilities"
DRAFT = ROOT / "examples/extensions/记忆.md"
KEY = "custom/" + DRAFT.name
DIGEST = "cd77169caf8e46745921247de174185d18c8846e23202fb687677debf9e8f1ef"


def python(*args):
    return subprocess.run(
        [sys.executable, "-B", "-X", "utf8", *args],
        cwd=ROOT, capture_output=True, timeout=30,
    )


# Install the audit hook only in the child. Count opens of input files, not
# reads of the cache, interpreter libraries or the independently checked output.
MEASURE = """
import json, runpy, sys
from pathlib import Path
sys.argv = sys.argv[1:]
folder = Path(sys.argv[1])
opened = []
def observe(event, args):
    if event == "open" and isinstance(args[0], str):
        path = Path(args[0])
        if path.parent == folder:
            opened.append(path.name)
sys.addaudithook(observe)
runpy.run_path(sys.argv[0], run_name="__main__")
print(json.dumps(sorted(opened)))
"""


class MemoryDraftTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()

    def test_optional_selection_in_both_projects(self):
        self.assertEqual(sha256(DRAFT.read_bytes()).hexdigest(), DIGEST)
        for case, target in (("library", "资料架"), ("inventory", "清单工具")):
            with self.subTest(project=case):
                project = self.root / case
                shutil.copytree(CASES / case, project, ignore=shutil.ignore_patterns("__pycache__"))

                def invoke(*args):
                    process = python("-m", "telosfold_app", "-C", project, *args)
                    self.assertEqual(process.returncode, 0, process.stderr)
                    return process.stdout

                def plan(goal):
                    return json.loads(invoke("--plan", goal))["protocols"]

                goal = f"给这个{target}装上记忆"
                invoke("init")
                dest = project / ".telosfold" / KEY
                self.assertNotIn(KEY, plan(goal))
                shutil.copyfile(DRAFT, dest)
                self.assertEqual(plan(goal), {KEY: DIGEST})
                both = plan(f"给这个{target}装上集群和记忆")
                self.assertEqual(set(both), {"swarm", KEY})
                self.assertEqual(both[KEY], DIGEST)
                self.assertEqual(set(plan("只要集群，不要记忆")), {"swarm"})
                self.assertNotIn(KEY, plan("给这个项目加上集群"))
                dest.unlink()
                self.assertNotIn(KEY, plan(goal))
                invoke("detach")
                self.assertFalse((project / ".telosfold").exists())

    def check_shelf(self, entry, *, historical):
        source = self.root / "class-a"
        shelf = self.root / "shelf"

        def read(owner):
            return python(entry, "read", owner, shelf, "01.md")

        source.mkdir()
        empty = read(source)
        self.assertNotEqual(empty.returncode, 0)
        self.assertEqual(empty.stdout, b"")
        for step, body in enumerate((b"chapter one", b"chapter two")):
            source.mkdir(exist_ok=True)
            (source / "01.md").write_bytes(body)
            (source / "index.json").write_text(
                json.dumps({"01.md": sha256(body).hexdigest()}), encoding="utf-8"
            )
            sync = python(entry, "sync", source, shelf)
            self.assertEqual(sync.returncode, 0, sync.stderr)
            source.rename(self.root / f"unavailable-{step}")
            offline = read(source)
            self.assertEqual(offline.returncode, 0, offline.stderr)
            self.assertEqual(offline.stdout, body)
            self.assertTrue(offline.stderr)

        other = read(self.root / "class-b")
        if historical:
            # Counterexample: the archived program actually returns A's lesson.
            self.assertEqual((other.returncode, other.stdout), (0, b"chapter two"))
        else:
            self.assertNotEqual(other.returncode, 0)
            self.assertEqual(other.stdout, b"")

    def test_archived_shelf_reproduces_wrong_owner(self):
        self.check_shelf(ROOT / "evidence/revisions/library/shelf.py", historical=True)

    def test_revised_shelf_rejects_wrong_owner(self):
        self.check_shelf(CASES / "library/shelf.py", historical=False)

    def test_inventory_reuses_only_applicable_history(self):
        docs = self.root / "docs"
        other = self.root / "elsewhere"
        output = self.root / "inventory.json"
        cache = self.root / "cache.json"
        for folder in (docs, other):
            folder.mkdir()
            (folder / "a").write_bytes(b"first")
            (folder / "b").write_bytes(b"next")

        def scan(folder, expected_opens):
            proc = python("-c", MEASURE, CASES / "inventory/catalog.py",
                          folder, "-o", output, "--cache", cache)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertEqual(json.loads(proc.stdout.splitlines()[-1]), expected_opens)
            truth = {p.name: {"bytes": p.stat().st_size, "sha256": sha256(p.read_bytes()).hexdigest()}
                     for p in folder.iterdir()}
            self.assertEqual(json.loads(output.read_bytes()), truth)
            output.unlink()  # The next run cannot pass by leaving an old file in place.

        scan(docs, ["a", "b"])
        scan(docs, [])
        (docs / "a").write_bytes(b"new first")
        scan(docs, ["a"])
        scan(other, ["a", "b"])
