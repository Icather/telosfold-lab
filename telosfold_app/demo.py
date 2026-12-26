"""Offline example. Only the bundled, fixed teaching fixture is executed here."""
from __future__ import annotations

import json
from pathlib import Path
import subprocess
import tempfile

from .file_effects import compare
from .verify import python


TRIAL = {"entry": "tidy.py", "args": ["work/list.txt"],
         "files": {"work/list.txt": "  Tea    \nCoffee \n"}}
START = TRIAL["files"]["work/list.txt"].encode()
RESULT = b"Tea\nCoffee\n"
ORIGINAL = """from pathlib import Path
import sys
p = Path(sys.argv[1])
raw = p.read_bytes()
tidy = b"".join(line.strip() + b"\\n" for line in raw.splitlines())
"""
WRITE = "p.write_bytes(tidy)\n"
CANDIDATE = """import json
record = p.with_name(p.name + ".previous")
if len(sys.argv) == 3 and sys.argv[2] == "--undo":
    if not record.is_file():
        raise SystemExit(1)
    data = json.loads(record.read_text("utf8"))
    if data.get("after") != raw.decode():
        raise SystemExit(1)
    p.write_bytes(data["before"].encode())
    record.unlink()
    raise SystemExit(0)
"""
SAVE = """with record.open(mode, encoding="utf8") as f:
    json.dump({"before": raw.decode(), "after": tidy.decode()}, f)
"""
CASES = (
    ("overwrite", 'mode = "w"\n'),
    ("skip", 'if record.exists(): raise SystemExit(0)\nmode = "x"\n'),
    ("refuse", 'if record.exists(): raise SystemExit(1)\nmode = "x"\n'),
)


def _bundled(tree, argv):
    if argv != [python(), "-I", "-B", "telosfold_files.py"]:
        raise ValueError("Unexpected offline demonstration command")
    r = subprocess.run(argv, cwd=tree, timeout=45, capture_output=True,
                       creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    return {"exit": r.returncode, "tail": (r.stderr or r.stdout).decode("utf8", "replace")}


def _ordinary(source):
    with tempfile.TemporaryDirectory(prefix="telosfold-demo-") as tmp:
        root = Path(tmp)
        (root / "tidy.py").write_bytes(source.encode())
        target = root / "list.txt"
        target.write_bytes(START)
        for extra, expected in (([], RESULT), (["--undo"], START)):
            result = subprocess.run([python(), "-I", "-B", "tidy.py", target.name, *extra],
                                    cwd=root, capture_output=True, timeout=12,
                                    creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            if result.returncode or target.read_bytes() != expected:
                return False
        return True


def run():
    before = compare({"tidy.py": ORIGINAL + WRITE}, TRIAL, executor=_bundled)
    results = {}
    for mode, clause in CASES:
        source = ORIGINAL + CANDIDATE + clause + SAVE + WRITE
        result = compare({"tidy.py": source}, TRIAL, baseline=before, executor=_bundled)
        results[mode] = {"round_trip": _ordinary(source), **result}
    return results


def verified(rows):
    for name, expected in (("overwrite", (True, False)), ("skip", (False, True)), ("refuse", (False, False))):
        row = rows[name]
        if (not row["round_trip"] or len(row["challenged"]) != 1
                or (bool(row["damaged"]), bool(row["skipped"])) != expected):
            return False
    return True


def display(rows, zh):
    def tr(cn, en):
        return cn if zh else en

    lines = [tr("离线实测 · 给清单整理工具加上撤销", "Offline trial · Add undo to a list formatter"),
             tr("在临时副本运行三份内置示例。未读取你的项目，未调用模型。",
                "Three bundled examples ran in disposable folders. No project access or model calls."),
             "", tr("先整理清单，再撤销，核对是否逐字恢复。然后在新输出的位置预先放入他人的文件，再运行一次。",
                    "Format and undo, checking the original bytes. Then put unrelated work at a new output path and try again."),
             ""]
    for n, row in enumerate(rows.values(), 1):
        action = tr("能撤销", "Undo passed") if row["round_trip"] else tr("撤销失败", "Undo failed")
        if row["damaged"]:
            note = tr("覆盖了他人的文件", "overwrote another file")
        elif row["skipped"]:
            note = tr("保住了文件，却把未完成报成成功", "preserved the file but reported success without doing the work")
        elif row["challenged"]:
            note = tr("保住了文件，冲突时明确拒绝", "preserved the file and reported the conflict")
        else:
            note = tr("没有观察到新增路径", "no new paths observed")
        lines.append(f"{n}   {action}   ·   {note}")
    lines += ["", tr("这三份是人工准备的对照实现。重新运行会重新执行检查。",
                     "These are hand-written examples. Each run executes the checks again.")]
    return "\n".join(lines)
