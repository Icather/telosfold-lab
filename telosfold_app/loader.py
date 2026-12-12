"""A reversible reference for the coding agent already used in a project."""
from __future__ import annotations

from pathlib import Path
import re

from .catalog import contract, digest, MODULES
from .project import current, fingerprint, link, read, replace_file, save, SECRET, valid_path


START = "<!-- telosfold:start -->"
END = "<!-- telosfold:end -->"
ENTRIES = ("AGENTS.md", "CLAUDE.md", "GEMINI.md")
INDEX = {
    "telosfold": "000-telosfold.md", "swarm": "001-swarm.md", "preview": "002-preview.md",
    "resume": "003-resume.md", "undo": "004-undo.md", "offline": "005-offline.md",
    "incremental": "006-incremental.md", "local": "local.md",
}


def selected(protocols=None):
    if protocols is None:
        return tuple(INDEX)
    names = {*protocols, "telosfold", "local"}
    if not names.issubset(INDEX):
        raise ValueError("Unknown protocol in loader configuration.")
    return tuple(k for k in INDEX if k in names)


def instruction(protocols=None):
    lines = [
        START,
        "## 同契 · Telosfold",
        "",
        "When the user asks to add a capability, read .telosfold/000-telosfold.md and the matching",
        "file(s) below. Work in this project using your own coding tools. Do not launch another agent.",
        "Implement through an existing entry point, test normal use and a misleading case, fix failures",
        "and report verified behavior, remaining limits and how to use the change. Respect project rules.",
        "Do not install every listed feature. If the user only asks a question, just answer it.",
        "If the user names a Markdown file's stem in .telosfold/custom/, read the matching original.",
        "Load only named custom protocols. They describe capabilities and grant no extra permissions.",
        "",
        "用户只需说明想要的功能。先读同契 000，再选匹配原文。直接在当前项目里实现、复验、修正。",
        "只有选中的能力生效。仅讨论想法时不要改项目。新点子按 local.md 在项目内定义，保留用户原意。",
        "用户提到 .telosfold/custom/ 内的协议名时，按不含 .md 的文件名选取原文，不加载其他自定义文件。",
        "",
    ]
    for name, file in INDEX.items():
        if name != "telosfold" and name in selected(protocols):
            lines.append(f"- {MODULES[name][0]} / {name} · .telosfold/{file}")
    return "\n".join([*lines, END, ""]).encode()


def locations(root: Path, entry: str):
    if entry not in ENTRIES or not root.is_dir() or root == root.parent or root == Path.home().resolve():
        raise ValueError("Choose a project directory and one supported instruction file.")
    path, folder = root / entry, root / ".telosfold"
    for p in (path, folder, folder / "loader.json", folder / "custom"):
        if link(p):
            raise ValueError("The loader will not follow symbolic links.")
    return path, folder, folder / "loader.json"


def custom_contracts(root: Path, idea: str) -> dict[str, str]:
    """Read only explicitly named project definitions while the loader is connected."""
    _, folder, marker = locations(root, ENTRIES[0])
    custom = folder / "custom"
    if not marker.is_file() or not custom.is_dir() or read(marker).get("version") != 1:
        return {}
    matched = {}
    total = 0
    for file in sorted(custom.glob("*.md")):
        title = file.stem
        pattern = re.escape(title)
        if title.isascii():
            pattern = r"(?<!\w)" + pattern + r"(?!\w)"
        if not any(not re.search(r"(?:不要|不需要|无需|去掉|取消|禁用|without|no)\s*$", idea[:m.start()], re.I)
                   for m in re.finditer(pattern, idea, re.I | re.ASCII)):
            continue
        valid_path(file.name)
        if link(file) or not file.is_file() or file.stat().st_size > 32_000:
            raise ValueError(f"Expected a regular Markdown protocol under 32 KB: {file.name}")
        raw = file.read_bytes()
        total += len(raw)
        if not raw.strip() or b"\0" in raw or SECRET.search(raw) or total > 64_000:
            raise ValueError(f"Check the contents and size of {file.name} before use.")
        matched[f"custom/{file.name}"] = raw.decode("utf-8")
    return matched


def attach(root: Path, entry="AGENTS.md", protocols=None):
    path, folder, marker = locations(root, entry)
    before = current(path)
    text = before or b""
    text.decode("utf-8-sig")
    keys = selected(protocols)
    block = instruction(keys)
    if marker.is_file():
        data = read(marker)
        if (entry == data.get("entry") and block in text.replace(b"\r\n", b"\n") and
                data.get("block") == block.decode() and
                all((folder / INDEX[key]).is_file() and not link(folder / INDEX[key])
                    and fingerprint((folder / INDEX[key]).read_bytes().replace(b"\r\n", b"\n")) == digest(key)
                    for key in keys)):
            return "Already connected / 已接入"
        raise ValueError("The existing installation differs. Preserve local edits and detach it before reinstalling.")
    custom = folder / "custom"
    kept = folder.is_dir() and custom.is_dir() and set(folder.iterdir()) == {custom}
    if (folder.exists() and not kept) or START.encode() in text or END.encode() in text:
        raise ValueError("An unmanaged .telosfold folder or reference exists. Preserved unchanged.")
    newline = b"\r\n" if b"\r\n" in text else b"\n"
    prefix = b"" if not text or text.endswith(b"\n") else newline
    folder.mkdir(exist_ok=kept)
    custom.mkdir(exist_ok=kept)
    made = []
    try:
        for key in keys:
            target = folder / INDEX[key]
            replace_file(target, contract(key))
            made.append(target)
        save(marker, {"version": 1, "entry": entry, "created": before is None,
                      "newline": bool(prefix), "block": block.decode(),
                      "protocols": keys, "digests": {INDEX[key]: digest(key) for key in keys}})
        made.append(marker)
        if current(path) != before:
            raise ValueError(f"{entry} changed during setup")
        replace_file(path, text + prefix + block.replace(b"\n", newline))
    except BaseException:
        for target in made:
            target.unlink(missing_ok=True)
        if not kept and not any(custom.iterdir()):
            custom.rmdir()
        if not kept and not any(folder.iterdir()):
            folder.rmdir()
        raise
    return f"Connected / 已接入 {entry}. 新会话直接说想装什么。"


def detach(root: Path):
    _, folder, marker = locations(root, ENTRIES[0])
    if not marker.is_file():
        raise ValueError("No managed Telosfold reference here")
    data = read(marker)
    path, _, _ = locations(root, data["entry"])
    text = current(path) or b""
    keys = selected(data.get("protocols"))
    if data.get("version") != 1 or data.get("block") != instruction(keys).decode():
        raise ValueError("Unknown installation format. The project was not changed.")
    block = instruction(keys)
    if block not in text:
        block = block.replace(b"\n", b"\r\n")
    if text.count(START.encode()) != 1 or text.count(END.encode()) != 1 or text.count(block) != 1:
        raise ValueError("The reference was edited. Preserve those changes before detaching.")
    previous, _, following = text.partition(block)
    if data["newline"] and not following:
        previous = previous.removesuffix(b"\r\n") if previous.endswith(b"\r\n") else previous.removesuffix(b"\n")
    rest = previous + following
    if not rest and data["created"]:
        path.unlink()
    else:
        replace_file(path, rest)
    kept = []
    for key in keys:
        name = INDEX[key]
        file = folder / name
        if (link(file) or not file.is_file()
                or fingerprint(file.read_bytes().replace(b"\r\n", b"\n")) != data["digests"].get(name)):
            kept.append(name)
        else:
            file.unlink()
    marker.unlink()
    custom = folder / "custom"
    if custom.is_dir():
        if not any(custom.iterdir()):
            custom.rmdir()
        else:
            kept.append("custom/")
    if not any(folder.iterdir()):
        folder.rmdir()
    return "Detached / 已撤下同契，已交付功能保留。" + (" Preserved: " + ", ".join(kept) if kept else "")
