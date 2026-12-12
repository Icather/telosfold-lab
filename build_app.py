"""Build the portable app and the small project used by the walkthrough."""
from __future__ import annotations

from hashlib import sha256
import argparse
import json
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_STORED

from telosfold_app.catalog import MODULES, contract
from telosfold_app.loader import INDEX

ROOT = Path(__file__).resolve().parent
MAIN = b"from telosfold_app.__main__ import main\nraise SystemExit(main())\n"


def archive(output: Path, members: dict[str, bytes]) -> Path:
    output.parent.mkdir(parents=True, exist_ok=True)
    with ZipFile(output, "w") as z:
        for name, data in sorted(members.items()):
            info = ZipInfo(name, (2026, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.compress_type = ZIP_STORED
            info.external_attr = 0o100644 << 16
            z.writestr(info, data)
    return output


def handbook() -> bytes:
    """One file for assistants which can read an attachment or project reference."""
    chunks = [
        "# 同契 · Telosfold\n\n"
        "将这份文件作为项目参考。用户提出功能需求时，先读 000，再按需读取匹配的原文。"
        "没有匹配原文的点子按最后一节处理。不要一次实施目录中的所有能力。"
        "仅讨论时不改动项目。沿用项目的权限和约束，使用当前编程工具实施。"
        "汇报实际检查结果、用法和局限。保留这份原文，项目选择另记。\n\n"
        "Use this file as a project reference. On a request to add a capability, use 000 plus the "
        "relevant originals, or the final section for an unlisted idea. Do not install every capability. "
        "For a question, answer only. Work within project permissions, test the actual entry point and "
        "report observed results, usage and limits in the user's language. Keep local choices separate.\n\n"
        "MIT · Icather · https://github.com/Icather/telosfold-lab\n",
        "\n".join(f"- {INDEX[key][:3] if key != 'local' else '+'} · {MODULES[key][0]} / {key} "
                  f"v{MODULES[key][1]}" for key in INDEX) + "\n",
    ]
    return b"\n---\n\n".join([*(s.encode() for s in chunks), *(contract(k) for k in INDEX),
                               (ROOT / "LICENSE").read_bytes()])


def site_catalog() -> bytes:
    data = {"license": (ROOT / "LICENSE").read_text(encoding="utf8"), "protocols": []}
    for name in INDEX:
        label, version, aliases = MODULES[name]
        original = contract(name)
        data["protocols"].append({
            "key": name, "id": INDEX[name][:3] if name != "local" else "+",
            "title": label, "version": version, "aliases": aliases,
            "sha256": sha256(original).hexdigest(), "source": original.decode("utf8"),
        })
    return (json.dumps(data, ensure_ascii=False, indent=2) + "\n").encode()


def build_cases(output: Path):
    files = ["LICENSE", "evidence/check_inventory.py", "evidence/check_library.py",
             "evidence/reproduce.py", "docs/data/adaptations.json", "docs/protocol/offline.zh-CN.md",
             "evidence/revisions/offline-0.1.0.zh-CN.md", "starter/catalog.py",
             "starter/tests/test_catalog.py"]
    for folder in ("examples/capabilities", "evidence/revisions/library"):
        files.extend(p.relative_to(ROOT).as_posix() for p in (ROOT / folder).rglob("*.py"))
    members = {p: (ROOT / p).read_bytes() for p in files}
    members["README.md"] = (ROOT / "CASES.md").read_bytes()
    return archive(output / "telosfold-cases.zip", members)


def build(output: Path):
    app = {"__main__.py": MAIN, "LICENSE": (ROOT / "LICENSE").read_bytes()}
    for path in (ROOT / "telosfold_app").glob("*.py"):
        app[path.relative_to(ROOT).as_posix()] = path.read_bytes()
    for key in MODULES:
        app[f"telosfold_app/contracts/{key}.zh-CN.md"] = contract(key)
    entry = archive(output / "telosfold.pyz", app)
    starter = {p: (ROOT / p).read_bytes() for p in ("starter/catalog.py", "starter/tests/test_catalog.py")}
    starter["LICENSE"] = app["LICENSE"]
    starter["telosfold.pyz"] = entry.read_bytes()
    starter["README.md"] = (ROOT / "STARTER.md").read_bytes()
    book = output / "telosfold.md"
    book.write_bytes(handbook())
    starter["telosfold.md"] = book.read_bytes()
    example = archive(output / "telosfold-starter.zip", starter)
    return entry, example, book


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sync-site", action="store_true", help="Refresh the protocol data for GitHub Pages")
    args = parser.parse_args()
    site = ROOT / "docs/data/protocols.json"
    if args.sync_site:
        site.write_bytes(site_catalog())
    if not site.exists() or site.read_bytes() != site_catalog():
        raise SystemExit("Check the changes, then run python build_app.py --sync-site")
    for item in (*build(ROOT / "dist"), build_cases(ROOT / "dist")):
        print(sha256(item.read_bytes()).hexdigest(), item.name)
