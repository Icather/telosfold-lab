"""Keep the model-facing schema separate from the compact saved-plan representation."""
from __future__ import annotations

import json

from ._file_trial import strict_loads

TEXT = {"type": "string"}
STRINGS = {"type": "array", "items": TEXT}


def obj(**fields):
    return {"type": "object", "additionalProperties": False, "properties": fields, "required": list(fields)}


INPUT = obj(path=TEXT, content=TEXT)
OUTPUT = obj(path=TEXT, kind={"type": "string", "enum": ["text", "lines", "copy_from", "json"]}, value=TEXT)
SPEC = {"anyOf": [{"type": "null"}, obj(
    entry=TEXT, original_args=STRINGS, args=STRINGS,
    files={"type": "array", "items": INPUT},
    expected_exit={"type": "integer"}, keep_all={"type": "boolean"},
    expected_files={"type": "array", "items": OUTPUT})]}

PROMPT = """file_trial: return null if paused, if no applicable Python or Node CLI
exists, or if neither version should write files. Otherwise supply a structured
object. Use the existing entry, original_args for a working OLD invocation and
args for the corresponding new operation. Each item of files is a fresh relative
path and its UTF-8 text content. For JSON inputs, content is the actual JSON text.
Include relevant existing data. Use small, contrasting examples. No shell, dry
runs, or guesses about internal filenames. For an ordinary edit, reproduce a real
change to an input. An old command that only displays results is fine if the
request specifies a new observable file result.
expected_exit: the specified status for this input, -1 if unknown. keep_all: true
only if this particular input explicitly requires cancellation with no changes
or new files, and the expected status is known. Partial success is different.
expected_files: list each public result you can determine for this input. Use []
if unknowable or cancelling. Required if the old command does not write anything.
For each path, kind specifies what the value string holds. copy_from means an
input fixture path to copy byte-for-byte, text means exact UTF-8, lines means
one string containing all lines separated by newline characters, json means
the complete JSON document as a string. JSON array order matters. Include
unrelated fields that should survive an in-place update. Use the request and
actual project evidence, not incidental formatting. These observations are
separate from observe(). Keep the total file trial under 6000 UTF-8 bytes.
"""


def pack(raw):
    """No extraction from prose or best-effort repairs of ambiguous JSON."""
    if raw is None:
        return ""
    if not isinstance(raw, dict) or set(raw) != set(SPEC["anyOf"][1]["properties"]):
        raise ValueError("Expected a complete structured file trial")
    out = {k: raw[k] for k in ("entry", "args", "original_args", "keep_all")}
    if type(raw["expected_exit"]) is not int:
        raise ValueError("Invalid expected status")
    if raw["expected_exit"] != -1:
        out["expected_exit"] = raw["expected_exit"]
    for field, spec in (("files", INPUT), ("expected_files", OUTPUT)):
        entries = raw[field]
        if not isinstance(entries, list):
            raise ValueError("Expected file entries")
        files = {}
        for row in entries:
            if (not isinstance(row, dict) or set(row) != set(spec["properties"])
                    or not all(isinstance(v, str) for v in row.values())):
                raise ValueError("Malformed file entry")
            path = row["path"]
            if path in files:
                raise ValueError("Duplicate file entry")
            if field == "files":
                files[path] = row["content"]
                continue
            kind, value = row["kind"], row["value"]
            if kind == "json":
                value = strict_loads(value)
            elif kind == "lines":
                value = value.splitlines()
            elif kind not in ("copy_from", "text"):
                raise ValueError("Unknown content comparison")
            files[path] = {kind: value}
        if files or field == "files":
            out[field] = files
    return json.dumps(out, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
