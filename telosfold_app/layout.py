"""Local preview of field names and types. No model, no network and no stored copy."""

from pathlib import Path
import stat

from ._file_trial import strict_loads
from .project import SECRET, blocked, link


def outline(path: Path) -> str:
    path = path.expanduser()
    if (path.suffix.lower() != ".json" or blocked(path.name) or link(path)
            or not stat.S_ISREG(path.stat().st_mode)):
        raise ValueError("Select a regular JSON example file.")
    with path.open("rb") as f:
        data = f.read(1_000_001)
    if len(data) > 1_000_000 or SECRET.search(data):
        raise ValueError("Use a small example without credentials.")
    try:
        value = strict_loads(data.decode("utf-8-sig"))
    except (ValueError, RecursionError) as e:
        raise ValueError("Expected a UTF-8 JSON example without duplicate keys.") from e
    if not isinstance(value, (list, dict)):
        raise ValueError("Choose a JSON object or array.")

    def shape(v, depth):
        if depth > 8:
            raise ValueError("Use a shallower example.")
        if isinstance(v, dict):
            if len(v) > 50 or any(len(k) > 90 or not k.isprintable() for k in v):
                raise ValueError("Too many or unusual keys. Use a smaller example.")
            return {k: shape(x, depth + 1) for k, x in v.items()}
        if isinstance(v, list):
            return [shape(v[0], depth + 1)] if v else []
        return {str: "string", int: "number", float: "number", bool: "boolean", type(None): "null"}[type(v)]

    import json
    body = json.dumps(shape(value, 0), ensure_ascii=False, separators=(",", ":"))
    if len(body.encode()) > 3000:
        raise ValueError("Use a smaller example.")
    return body


def example_answer(path, zh):
    note = ("现有文件的结构示例。保留字段名，值只标类型，数组只看首项。"
            if zh else "Existing file layout. Field names retained, values shown as types, first array items only.")
    return note + "\n" + outline(path)
