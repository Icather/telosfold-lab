"""Offline checks for the portable definitions and reversible project connection."""
from contextlib import redirect_stdout
from hashlib import sha256
from io import StringIO
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile

from build_app import build, ROOT, site_catalog
from telosfold_app.__main__ import main
from telosfold_app.agent import brief, child_environment
from telosfold_app.catalog import MODULES, choose, contract, digest
from telosfold_app.loader import attach, custom_contracts, detach, INDEX, ENTRIES
from unittest.mock import patch


class LoaderTests(unittest.TestCase):
    def test_site_offers_the_exact_protocol_sources(self):
        self.assertEqual((ROOT / "docs/data/protocols.json").read_bytes(), site_catalog())
        for key in INDEX:
            if key != "local":
                self.assertIn(f"v{MODULES[key][1]}", contract(key).decode())

    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()

    def test_catalog_and_routing(self):
        self.assertEqual([INDEX[k][:3] for k in MODULES if k != "local"], [f"{i:03d}" for i in range(7)])
        for word, key in (("同契", "telosfold"), ("蜂群", "swarm"), ("预览", "preview"), ("resume", "resume"),
                          ("中断后继续", "resume"), ("撤销", "undo"), ("offline", "offline"),
                          ("incremental", "incremental"), ("只看 txt", "local"), ("pseudoundo", "local")):
            self.assertEqual(choose(word), (key,))
        self.assertEqual(choose("不要预览，只要增量更新"), ("incremental",))
        self.assertEqual(choose("断点续跑，还能预览"), ("preview", "resume"))
        self.assertEqual(choose("undo", ["offline", "offline"]), ("offline",))
        with self.assertRaises(ValueError):
            choose("", "missing")
        with self.assertRaises(ValueError):
            contract("../other")

    def test_same_complete_text_in_unrelated_projects(self):
        for k in MODULES:
            content = contract(k)
            self.assertEqual(digest(k), sha256(content).hexdigest())
            self.assertIn("协议" if k != "local" else "能力", content.decode())
        for text in ("lead = 'chosen here'", "def plan(): pass"):
            prompt = brief("预览和撤销", choose("预览和撤销"), {"main.py": text})
            for key in ("telosfold", "preview", "undo"):
                self.assertEqual(prompt.count(contract(key).decode()), 1)
            self.assertNotIn(contract("offline").decode(), prompt)
            self.assertIn(text, prompt)
        self.assertNotIn("chosen here", prompt)

    def test_all_entry_types_preserve_content_and_line_endings(self):
        for entry in ENTRIES:
            path = self.root / entry
            for before in (None, b"", b"A\n", b"line", b"a\r\nb", b"\xef\xbb\xbfA\r\n"):
                if before is not None:
                    path.write_bytes(before)
                attach(self.root, entry)
                seen = path.read_bytes()
                self.assertTrue(seen.startswith(before or b""))
                self.assertIn("Already", attach(self.root, entry))
                self.assertEqual(path.read_bytes(), seen)
                for key, file in INDEX.items():
                    self.assertEqual((self.root / ".telosfold" / file).read_bytes(), contract(key))
                detach(self.root)
                self.assertFalse((self.root / ".telosfold").exists())
                self.assertEqual(path.read_bytes() if path.exists() else None, before)
                path.unlink(missing_ok=True)

    def test_subset_and_later_writing(self):
        doc = self.root / "AGENTS.md"
        doc.write_bytes(b"start")
        attach(self.root, protocols=["undo"])
        self.assertIn("004-undo.md", doc.read_text(encoding="utf-8"))
        self.assertNotIn("001-swarm.md", doc.read_text(encoding="utf-8"))
        self.assertFalse((self.root / ".telosfold/001-swarm.md").exists())
        doc.write_bytes(doc.read_bytes().replace(b"\n", b"\r\n") + b"later")
        custom = self.root / ".telosfold/004-undo.md"
        custom.write_bytes(b"my own notes")
        detach(self.root)
        self.assertEqual(doc.read_bytes(), b"start\r\nlater")
        self.assertEqual(custom.read_bytes(), b"my own notes")

    def test_user_edits_are_not_discarded(self):
        doc = self.root / "AGENTS.md"
        attach(self.root)
        doc.write_bytes(doc.read_bytes().replace(b"Work in this", b"Edited"))
        before = doc.read_bytes()
        with self.assertRaises(ValueError):
            detach(self.root)
        with self.assertRaises(ValueError):
            attach(self.root)
        self.assertEqual(doc.read_bytes(), before)
        self.assertTrue((self.root / ".telosfold/loader.json").exists())

    def test_unmanaged_folder_preserved(self):
        folder = self.root / ".telosfold"
        folder.mkdir()
        with self.assertRaises(ValueError):
            attach(self.root)
        self.assertEqual(list(folder.iterdir()), [])

    def test_external_protocol_is_matched_by_name_and_survives_detach(self):
        attach(self.root)
        folder = self.root / ".telosfold/custom"
        custom = folder / "多后缀.md"
        custom.write_bytes("允许多选。要能排除文件名中间相同的片段。\r\n".encode())
        (folder / "other.md").write_bytes(b"unrelated")
        self.assertEqual(custom_contracts(self.root, "给我多后缀筛选"),
                         {"custom/多后缀.md": custom.read_bytes().decode()})
        self.assertFalse(custom_contracts(self.root, "不要多后缀"))
        self.assertFalse(custom_contracts(self.root, "another"))
        detach(self.root)
        self.assertTrue(custom.exists())
        self.assertFalse(custom_contracts(self.root, "给我多后缀筛选"))
        attach(self.root)
        self.assertTrue(custom_contracts(self.root, "给我多后缀筛选"))
        custom.unlink()
        self.assertFalse(custom_contracts(self.root, "给我多后缀筛选"))

    def test_local_preview_does_not_write(self):
        with redirect_stdout(StringIO()) as out:
            self.assertEqual(main(["init", "-C", str(self.root), "--protocol", "preview", "--plan"]), 0)
        self.assertIn("preview", out.getvalue())
        self.assertNotIn("swarm", out.getvalue())
        self.assertFalse(list(self.root.iterdir()))

    def test_environment_excludes_session_and_unrelated_variables(self):
        with patch("os.environ", {**os.environ, "TELOSFOLD_HOME": "local", "RANDOM_PRIVATE_VALUE": "secret",
                                       "CODEX_THREAD_ID": "example", "TEST_ACCESS_TOKEN": "secret"}):
            self.assertFalse({"TELOSFOLD_HOME", "RANDOM_PRIVATE_VALUE", "CODEX_THREAD_ID", "TEST_ACCESS_TOKEN"}
                             .intersection(child_environment()))

    def test_deterministic_download_and_entry(self):
        app, kit, handbook = build(self.root / "one")
        copies = build(self.root / "two")
        self.assertEqual([x.read_bytes() for x in (app, kit, handbook)], [x.read_bytes() for x in copies])
        for key in INDEX:
            self.assertEqual(handbook.read_bytes().count(contract(key)), 1)
        with ZipFile(kit) as archive:
            self.assertEqual(archive.read("telosfold.pyz"), app.read_bytes())
            archive.extractall(self.root / "release")
        out = self.root / "release"
        def run(*args):
            return subprocess.check_output([sys.executable, "-X", "utf8", "telosfold.pyz", *args],
                                           cwd=out, encoding="utf8")
        data = json.loads(run("list", "--json"))
        self.assertEqual({item["name"]: item["sha256"] for item in data}, {k: digest(k) for k in MODULES})
        self.assertIn("preview", run("-C", "starter", "--plan", "add a preview"))
        run("-C", "starter", "init", "--entry", "CLAUDE.md")
        self.assertTrue((out / "starter/CLAUDE.md").is_file())
        run("-C", "starter", "detach")
        self.assertFalse((out / "starter/CLAUDE.md").exists())
