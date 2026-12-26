"""Learn new output paths in one copy and challenge them in fresh copies."""
from __future__ import annotations

import json
import pkgutil
from pathlib import Path
import re
import shutil
import tempfile

from .project import is_test, materialize, SECRET, valid_path
from .verify import python, run_test


INSTRUCTION = """file_trial: if the project has a Python or Node file-writing CLI, provide
a STRING encoding {"entry":"tool.py","args":["work/note.txt"],"files":{"work/note.txt":"..."}}
for one ordinary successful invocation that already makes a real change in the
original. Use its default writing mode, NOT the proposed new feature, a dry run
or a help command. Pick a tiny input that changes. Use the real existing script,
relative paths, and fresh fixture names. Never predict or name generated outputs,
and never give a shell command. No imports or setup. This trial is separate from
observe(). For other projects or if no such invocation is available, use "".
"""


def parse(text, files):
    if not text.strip():
        return None
    if len(text.encode()) > 6000 or SECRET.search(text.encode()):
        raise ValueError("Invalid file trial size or contents")
    obj = json.loads(text)
    if not isinstance(obj, dict) or set(obj) != {"entry", "args", "files"}:
        raise ValueError("Expected an entry, argument list and small fixture")
    entry = obj["entry"]
    if (not isinstance(entry, str) or entry not in files or is_test(entry)
            or valid_path(entry).suffix.lower() not in (".py", ".cjs", ".js", ".mjs")):
        raise ValueError("A file trial needs an existing Python or Node entry")
    args, fixture = obj["args"], obj["files"]
    if (not isinstance(args, list) or len(args) > 20
            or any(not isinstance(a, str) or len(a) > 240 or re.search(
                r"[\x00-\x1f\\:]|(?:^|=)/|(?:^|/|=)\.\.(?:/|$)", a) for a in args)):
        raise ValueError("Use only local arguments for the file trial")
    if not isinstance(fixture, dict) or not fixture or len(fixture) > 12:
        raise ValueError("Expected 1 to 12 small file inputs")
    known = {k.casefold() for k in files}
    for name, content in fixture.items():
        valid_path(name)
        if not isinstance(content, str) or "\0" in content or name.casefold() in known:
            raise ValueError("The trial fixture must be new text, separate from the project")
        known.add(name.casefold())
    return obj


def compare(files, trial, *, baseline=None, executor=run_test):
    """Check new output paths. The sandbox owns creation, observation and cleanup."""
    entry = trial["entry"]
    invocation = ([python(), "-B"] if entry.lower().endswith(".py") else
                  [shutil.which("node") or "node"])
    config = {"command": [*invocation, "./" + entry, *trial["args"]],
              "fixture": trial["files"], "baseline": baseline}
    reserved = {"telosfold_files.py", "telosfold_files.json"}
    if (set(files) & set(trial["files"]) or
            any(p.casefold().split("/")[0] in reserved for p in (*files, *trial["files"]))):
        raise ValueError("The file trial would overwrite an input")
    worker = pkgutil.get_data("telosfold_app", "_file_trial.py")
    if not worker:
        raise RuntimeError("Missing file trial worker")
    with tempfile.TemporaryDirectory(prefix="telosfold-files-", ignore_cleanup_errors=True) as tmp:
        tree = Path(tmp).resolve()
        materialize(tree, {**files, **trial["files"], "telosfold_files.py": worker.decode("utf8"),
                           "telosfold_files.json": json.dumps(config, ensure_ascii=True)})
        raw = executor(tree, [python(), "-I", "-B", "telosfold_files.py"])
    if raw["exit"]:
        raise ValueError("File trial failed. " + raw["tail"][-350:])
    report = json.loads(raw.get("observation", raw["tail"]))
    fields = {"created", "changed"} if baseline is None else {
        "created", "changed", "challenged", "damaged", "skipped"}
    if not isinstance(report, dict) or set(report) != fields or any(
            not isinstance(v, list) or not all(isinstance(k, str) for k in v)
            for v in report.values()):
        raise ValueError("Unexpected file trial observations")
    if baseline is not None and (set(report["challenged"]) !=
                                 set(report["created"]) - set(baseline["created"])):
        raise ValueError("Incomplete file trial observations")
    return report


def summary(report, zh=True):
    if not report or "challenged" not in report:
        return ""
    if report["damaged"]:
        return (("× 已有同名文件被改动或移除 · " if zh else "× Existing files changed or removed · ")
                + ", ".join(report["damaged"]))
    if report.get("skipped"):
        return (("× 未完成原操作却返回成功 · " if zh else "× Successful exit but original action skipped · ")
                + ", ".join(report["skipped"]))
    count = len(report["challenged"])
    if not count:
        return "本次操作未发现新增文件路径。" if zh else "No additional file paths seen in this operation."
    return ((f"✓ {count} 个新增路径的同名文件保留完好。" if zh
             else f"✓ Unrelated files preserved at {count} new paths."))
