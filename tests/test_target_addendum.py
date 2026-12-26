"""The examples may supply the same acceptance text to both independent roles."""
from contextlib import redirect_stdout
import hashlib
from io import StringIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from telosfold_app import agent, independent
from telosfold_app.__main__ import main
from telosfold_app.loader import attach, detach
from telosfold_app.runner import inputs, resolve_protocols

HERE = Path(__file__).resolve().parents[1] / "docs" / "decide"


class TargetAddendumTests(unittest.TestCase):
    def test_shared_clause_stays_with_the_named_capability(self):
        for filename, extension, goal, other in [
            ("acceptance.zh-CN.md", "记忆", "给海风车队加上记忆", "给库存表加上盘点"),
            ("acceptance.zh-CN.md", "盘点", "把盘点结果填回这张表", "给车队加上记忆"),
            ("acceptance.md", "stocktake", "Sync the stocktake", "Add a ledger"),
            ("acceptance.md", "memory", "Give this team memory", "Add a counter"),
        ]:
            with self.subTest(extension=extension), TemporaryDirectory() as d:
                root = Path(d)
                (root / "main.py").write_text("print(42)\n", encoding="utf-8")
                attach(root)
                folder = root / ".telosfold" / "custom"
                folder.mkdir(exist_ok=True)
                source = (HERE / filename).read_text(encoding="utf-8")
                raw = ("# " + extension + "\n\n" + source).encode()
                custom = folder / (extension + ".md")
                custom.write_bytes(raw)
                key = "custom/" + custom.name
                names, chosen = resolve_protocols(root, goal)
                self.assertEqual(chosen, {key: raw.decode()})
                self.assertFalse(resolve_protocols(root, other)[1])
                files = inputs(root)
                self.assertEqual(list(files), ["main.py"])
                for prompt in (agent.brief(goal, names, files, custom=chosen),
                               independent.prompt(goal, names, files, chosen)):
                    self.assertEqual(prompt.count(source), 1)
                stdout = StringIO()
                with patch("telosfold_app.__main__.install", side_effect=AssertionError), redirect_stdout(stdout):
                    status = main(["-C", d, "--independent", "--plan", goal])
                self.assertEqual(status, 0)
                plan = json.loads(stdout.getvalue())
                self.assertTrue(plan["independent"])
                self.assertEqual(plan["protocols"][key], hashlib.sha256(raw).hexdigest())
                detach(root)
                self.assertFalse(resolve_protocols(root, goal)[1])
                self.assertEqual(custom.read_bytes(), raw)
