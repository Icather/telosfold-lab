"""Run with python -m telosfold_app or the downloadable telosfold.pyz."""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import sys

from . import __version__
from .catalog import MODULES, digest, choose
from .loader import attach, detach, ENTRIES, INDEX, selected
from .project import read
from .independent import describe
from .file_effects import summary as file_summary
from .runner import (apply_run, can_answer, directory, history, inputs, install, manifest, recheck,
                     resolve_protocols, undo_run)


def parse(argv):
    parser = argparse.ArgumentParser(
        prog="telosfold",
        description="同契 · Say the capability you want. Telosfold adapts a trusted project and tests the change.",
        epilog='Examples: telosfold "给项目加上断点续跑" | telosfold init | telosfold undo',
    )
    parser.add_argument("request", nargs="*", metavar="IDEA",
                        help="An idea, or gui / init / detach / list / status / history / diff / apply / undo / recheck [ID]")
    parser.add_argument("--version", action="version", version=f"Telosfold {__version__}")
    parser.add_argument("-C", "--project", type=Path, default=Path.cwd(), help="Project directory")
    parser.add_argument("--entry", choices=ENTRIES, default="AGENTS.md", help="Instruction file for init")
    parser.add_argument("--protocol", action="append", choices=list(MODULES),
                        help="Choose a contract explicitly. Repeat to combine capabilities.")
    parser.add_argument("--model", default=os.environ.get("TELOSFOLD_MODEL"), help="Local Codex model name")
    parser.add_argument("--check", action="append", default=[], metavar="COMMAND",
                        help="Additional trusted check, e.g. --check 'node example.js --check'")
    parser.add_argument("--attempts", type=int, choices=range(1, 5), default=2)
    parser.add_argument("--timeout", type=int, default=600, help="Seconds for each AI call")
    parser.add_argument("--json-shape", type=Path, metavar="FILE",
                        help="Show JSON field names and types locally. Keys may contain private data.")
    parser.add_argument("--demo", action="store_true",
                        help="Run three bundled undo examples locally without a model or your project")
    parser.add_argument("--audit", action="store_true",
                        help="Use one model call to check current behavior only, without implementing")
    parser.add_argument("--answer-to", metavar="RUN_ID",
                        help="Answer one pending question, keeping the original request and protocols")
    parser.add_argument("--independent", action="store_true",
                        help="One extra model call to freeze use, boundary and regression checks before coding")
    parser.add_argument("--preview", action="store_true", help="Generate and verify without writing the project")
    parser.add_argument("--plan", action="store_true", help="List protocol and input files without any model call")
    parser.add_argument("--json", action="store_true", help="Machine-readable output")
    return parser.parse_intermixed_args(argv)


def report(root, record, raw=False):
    if raw:
        print(json.dumps(record, ensure_ascii=False, indent=2))
        return
    print(record["status"], record["module"], record["id"])
    print({"confirmed": "本次观察符合预期，未改动项目 / Observations match",
           "mismatch": "实测与预期不同，未改动项目 / Observations differ",
           "review": "已验证，尚未写回 / Ready for review",
           "applied": "已写回项目 / Applied", "undone": "已撤回 / Undone",
           "failed": "验收未通过，未写回 / Checks failed",
           "blocked": "缺少必要条件，未写回 / Blocked",
           "interrupted": "运行中断 / Interrupted"}.get(record["status"], ""))
    after = record["attempts"][-1].get("independent") if record.get("attempts") else None
    if record.get("audit_only"):
        after = record.get("independent", {}).get("before")
    for line in describe(record.get("independent"), after):
        print(line)
    if can_answer(record):
        mode = "--audit" if record.get("audit_only") else "--preview"
        print('telosfold --answer-to ' + record["id"] + ' ' + mode + ' "<your decision>"')
    if record["status"] in ("confirmed", "mismatch"):
        print("telosfold recheck " + record["id"])
    if record.get("attempts"):
        last = record["attempts"][-1]
        reply = last.get("reply", {})
        if reply:
            print("AI 说明 / Agent notes")
        for key in ("acceptance", "outcome", "approach", "limitations"):
            if reply.get(key):
                print(reply[key])
        if last.get("failure"):
            print(last["failure"][-900:])
        if last.get("checks"):
            print("同契实测 / Host checks")
            for stage, checks in last["checks"].items():
                for check in checks:
                    print(f"  {stage:<7} exit={check['exit']}  {check['command']}")
    for file in record.get("changed", []):
        print(" ", file)
    if record.get("error"):
        print(record["error"])
    if record["status"] == "review":
        print("diff " + record["id"] + "  |  apply " + record["id"])
    print(directory(root) / record["id"] / "record.json")


def main(argv=None):
    args = parse(sys.argv[1:] if argv is None else argv)
    root = args.project.expanduser().resolve()
    words = args.request
    if args.answer_to is not None:
        words = ["run", *words]  # Even a one-word reply like "undo" is not an action.
    action = words[0] if words else "list"
    try:
        if args.json_shape is not None:
            if words or args.demo or args.audit or args.check or args.preview or args.plan or args.independent or args.protocol:
                raise ValueError("Use --json-shape on its own. It only previews a local example.")
            from .layout import outline
            print(outline(args.json_shape))
            return 0
        if args.demo:
            if words or args.audit or args.check or args.preview or args.plan or args.independent or args.protocol:
                raise ValueError("Use --demo by itself or with --json.")
            from . import demo
            from .desktop import language
            rows = demo.run()
            print(json.dumps(rows, indent=2) if args.json else
                  demo.display(rows, language().lower().startswith(("zh", "chinese"))))
            return 0 if demo.verified(rows) else 1
        if args.audit and (action in ("apply", "undo", "recheck", "status", "init", "detach", "list",
                                      "diff", "history", "gui") or args.preview or args.check):
            raise ValueError("Use --audit with a capability request only.")
        if args.answer_to is not None and (args.plan or args.protocol):
            raise ValueError("An answer keeps the original plan. Use --preview to inspect the result.")
        if words == ["gui"]:
            from .desktop import launch
            return launch(root, args.model, independent_check=args.independent)
        if action == "recheck":
            if len(words) > 2 or args.plan or args.preview or args.independent or args.check or args.protocol:
                raise ValueError("Use recheck [ID] on a trusted project, with --json if needed.")
            current = recheck(root, words[1] if len(words) == 2 else "")
            if args.json:
                print(json.dumps(current, ensure_ascii=False, indent=2))
            else:
                print(current["idea"], current["id"])
                print(current["subject"])
                if current.get("file_effects"):
                    print(file_summary(current["file_effects"]))
                for role, ok in current["match"].items():
                    print(role, "通过 / pass" if ok else "未通过 / fail")
                    if not ok:
                        print("预期 / expected", current["expected"][role])
                        print("实测 / observed", current["actual"][role])
            return 0 if current["passed"] else 1
        if words == ["history"]:
            rows = [{k: record[k] for k in ("id", "status", "module", "idea")}
                    for record in map(read, history(root))]
            if args.json:
                print(json.dumps(rows, ensure_ascii=False, indent=2))
            else:
                for row in rows:
                    print(*row.values())
            return 0
        if action == "diff" and len(words) <= 2:
            paths = [p.parent / "changes.diff" for p in history(root)
                     if len(words) == 1 or p.parent.name == words[1]]
            if not paths or not paths[0].is_file():
                raise ValueError("No verified diff in this run.")
            print(paths[0].read_text(encoding="utf8"), end="")
            return 0
        if action == "list" and len(words) <= 1:
            catalog = [{"name": name, "title": MODULES[name][0], "version": MODULES[name][1],
                        "file": file, "sha256": digest(name)} for name, file in INDEX.items()]
            if args.json:
                print(json.dumps(catalog, ensure_ascii=False, indent=2))
            else:
                for row in catalog:
                    print(row["file"].split("-")[0].replace("local.md", " + "), row["name"],
                          row["title"], "v" + row["version"])
                print('telosfold init   |   telosfold "给这个项目加上执行预览"   |   telosfold --help')
            return 0
        if action in ("apply", "undo", "status") and len(words) <= 2:
            ident = words[1] if len(words) == 2 else ""
            if action == "status":
                paths = [p for p in history(root) if not ident or p.parent.name == ident]
                if not paths:
                    print("[]" if args.json else "No runs / 暂无运行记录")
                    return 0
                result = read(paths[0])
            elif args.preview or args.plan:
                raise ValueError("Use status to inspect a previous run.")
            else:
                result = (apply_run if action == "apply" else undo_run)(root, ident)
            report(root, result, args.json)
            return 0
        if action == "detach" and len(words) == 1:
            if args.preview or args.plan:
                raise ValueError("detach does not accept preview flags")
            print(detach(root))
            return 0
        idea = " ".join(words[1:] if action == "run" else words).strip()
        if not idea or args.timeout <= 0:
            raise ValueError("Provide a goal and a positive timeout.")
        names = choose(idea, args.protocol)
        if args.audit and args.answer_to is None and names == ("telosfold",):
            raise ValueError("For an audit, specify the capability to check.")
        if args.answer_to is None and (words == ["init"] or names == ("telosfold",)):
            if args.preview or args.plan:
                print(f"{args.entry} + .telosfold/ ({', '.join(selected(args.protocol))})")
            else:
                print(attach(root, args.entry, args.protocol))
            return 0
        if args.plan:
            files = inputs(root)
            names, custom = resolve_protocols(root, idea, args.protocol)
            print(json.dumps({"module": "+".join([*names, *custom]), "telosfold_sha256": digest("telosfold"),
                              "protocols": {**{k: digest(k) for k in names}, **manifest(custom)},
                              "files": list(files), "independent": args.independent or args.audit,
                              "audit_only": args.audit},
                             ensure_ascii=False, indent=2))
            return 0
        record = install(root, idea, protocol=args.protocol, model=args.model, checks=args.check,
                         attempts=args.attempts, timeout=args.timeout, preview=args.preview,
                         independent_check=args.independent, answer_to=args.answer_to, audit_only=args.audit,
                         notify=lambda s: print(s, file=sys.stderr, flush=True))
        report(root, record, args.json)
        return 0 if record["status"] in ("applied", "review", "confirmed") else 1
    except (ValueError, OSError, RuntimeError, ImportError) as exc:
        print(f"Telosfold: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
