"""The same frozen text is used by the in-project loader and the terminal."""
from __future__ import annotations

from hashlib import sha256
from importlib import resources
from pathlib import Path
import re


MODULES = {
    "telosfold": ("同契", "0.1.0", ("同契协议", "装同契", "装上同契", "加载同契", "telosfold protocol")),
    "swarm": ("集群", "0.1.2", ("集群", "蜂群", "群体协作", "多机协作", "swarm", "flocking")),
    "preview": ("执行预览", "0.1.0", ("执行预览", "预演", "试运行", "预览", "先看看", "先看一下", "dry run", "dry-run", "preview")),
    "resume": ("断点续跑", "0.1.0", ("断点", "续跑", "接着跑", "从上次", "中断后继续", "resumable", "resume", "checkpoint")),
    "undo": ("撤销", "0.1.0", ("撤销", "撤回操作", "可回退", "undo")),
    "offline": ("离线可用", "0.1.1", ("离线", "脱机", "没网", "断网", "offline")),
    "incremental": ("增量更新", "0.1.0", ("增量", "只重算", "只更新变动", "incremental")),
    "local": ("项目内能力", "0.1.0", ()),
}


def choose(idea: str, specified=None) -> tuple[str, ...]:
    """Return the relevant originals. Ambiguous wording always goes to the agent intact."""
    if specified:
        names = (specified,) if isinstance(specified, str) else tuple(dict.fromkeys(specified))
        if any(k not in MODULES for k in names):
            raise ValueError(f"Unknown protocol {specified}")
        if len(names) > 1 and "telosfold" in names:
            raise ValueError("000 already accompanies each capability. Use init to attach it.")
        return names
    lower = idea.casefold()
    if lower.strip() in ("同契", "telosfold"):
        return ("telosfold",)
    hits = []
    for name, (_, _, phrases) in MODULES.items():
        for phrase in phrases:
            pattern = re.escape(phrase) if not phrase.isascii() else r"(?<!\w)" + re.escape(phrase) + r"(?!\w)"
            if any(not re.search(r"(?:不要|不需要|无需|去掉|取消|禁用|without|no)\s*$", lower[:m.start()])
                   for m in re.finditer(pattern, lower, re.ASCII)):
                hits.append(name)
                break
    if len(hits) > 1 and "telosfold" in hits:
        hits.remove("telosfold")
    return tuple(hits) or ("local",)


def contract(name: str) -> bytes:
    if name not in MODULES:
        raise ValueError(f"Unknown protocol {name}")
    file = name + ".zh-CN.md"
    bundled = resources.files("telosfold_app").joinpath("contracts").joinpath(file)
    if bundled.is_file():
        return bundled.read_bytes()
    return (Path(__file__).resolve().parents[1] / "docs/protocol" / file).read_bytes()


def digest(name: str) -> str:
    return sha256(contract(name)).hexdigest()
