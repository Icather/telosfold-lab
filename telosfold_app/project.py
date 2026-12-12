"""Read bounded project snapshots, stage exact edits and apply with conflict checks."""
from __future__ import annotations

from hashlib import sha256
from pathlib import Path, PurePosixPath, PureWindowsPath
import difflib
import json
import os
import re
import shutil
import stat
import subprocess
import tempfile


LIMIT = 220_000
OMIT = {".git", ".hg", ".svn", ".idea", ".vscode", ".codex", ".claude", ".github",
        ".telosfold", ".venv", "venv", "node_modules", "__pycache__", ".tox", ".pytest_cache",
        "build", "target", ".mypy_cache", "dist", ".next", "coverage", ".ssh", ".aws",
        ".npmrc", ".netrc", ".pypirc", ".gitconfig", "auth.json", "credentials.json",
        "secrets.json", "id_rsa", "id_ed25519", "agents.md", "claude.md", "gemini.md",
        ".telosfold-state", ".gnupg", ".kube", ".azure", ".gcloud", ".config", ".docker",
        "credentials", "credentials.yml", "secrets.yml", "secrets.yaml", "token.json"}
SKIP = {".png", ".jpg", ".jpeg", ".webp", ".gif", ".mp4", ".mp3", ".wav", ".woff",
        ".woff2", ".zip", ".gz", ".tar", ".pdf", ".pyc", ".exe", ".dll", ".bin",
        ".key", ".pem", ".pfx", ".sqlite", ".db", ".p12", ".pyz", ".kdbx", ".pyd"}
SECRET = re.compile(rb"-----BEGIN [A-Z ]*PRIVATE KEY|(?:gh[pousr]_|github_pat_|sk-(?:proj-)?)[A-Za-z0-9_-]{24,}")


def fingerprint(data: bytes) -> str:
    return sha256(data).hexdigest()


def blocked(name: str) -> bool:
    name = name.casefold()
    return name in OMIT or name.startswith(".env") or Path(name).suffix in SKIP


def valid_path(name: str):
    if not isinstance(name, str) or not name or len(name) > 500:
        raise ValueError("Expected a relative file path")
    parts = name.split("/")
    reserved = getattr(os.path, "isreserved", None)
    if any(p in ("", ".", "..") or p != p.strip() or p.endswith(".") or blocked(p)
           or re.search(r'[\x00-\x1f\\:*?"<>|]', p)
           or (reserved(p) if reserved else PureWindowsPath(p).is_reserved()) for p in parts):
        raise ValueError(f"Unsafe or excluded file path: {name!r}")
    return PurePosixPath(name)


def link(path: Path) -> bool:
    if path.is_symlink():
        return True
    return bool(path.exists() and getattr(path.lstat(), "st_file_attributes", 0) & 0x400)


def inside(root: Path, name: str) -> Path:
    path = root
    for part in valid_path(name).parts:
        path = path / part
        if link(path):
            raise ValueError(f"Refusing a link at {name!r}")
    if not path.resolve().is_relative_to(root.resolve()):
        raise ValueError(f"Path leaves project: {name!r}")
    return path


def is_test(name: str) -> bool:
    lower = name.casefold()
    return (bool(set(lower.split("/")) & {"tests", "test", "spec", "__tests__", "fixtures"}) or
            bool(re.search(r"(^|/)test_[^/]+\.py$|[._](?:spec|test)\.[cm]?[jt]s$|_test\.\w+$", lower)))


def sources(root: Path):
    if (root / ".git").exists() and not shutil.which("git"):
        raise RuntimeError("Git is needed to list tracked files.")
    if shutil.which("git"):
        result = subprocess.run(["git", "-C", str(root), "ls-files", "--cached", "-z"],
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                                env={**os.environ, "LC_ALL": "C"})
        if result.returncode == 0:
            for raw in result.stdout.split(b"\0"):
                if raw:
                    yield raw.decode("utf-8")
            return
        if (root / ".git").exists() or b"not a git repository" not in result.stderr.lower():
            raise RuntimeError("Could not enumerate the Git working tree. Check the project path and Git access.")
    for base, dirs, files in os.walk(root):
        base = Path(base)
        dirs[:] = sorted(d for d in dirs if not blocked(d) and not link(base / d)
                         and not (base / d / ".git").exists())
        for name in sorted(files):
            yield (base / name).relative_to(root).as_posix()


def snapshot(root: Path, owned=()) -> dict[str, str]:
    if not root.is_dir() or root == Path.home().resolve() or root == root.parent:
        raise ValueError("Select one project directory, not a drive or home directory")
    files = {}
    total = 0
    # Keep previous runs' additions visible without staging other untracked files.
    for name in sorted(set(sources(root)).union(owned)):
        if any(blocked(p) for p in name.split("/")):
            continue
        path = inside(root, name)
        if not path.is_file():
            continue
        if path.stat().st_size > LIMIT:
            raise ValueError(f"{name} exceeds the snapshot budget. Use init with your existing coding agent.")
        raw = path.read_bytes()
        if b"\0" in raw:
            continue
        try:
            text = raw.decode("utf-8")
        except UnicodeDecodeError:
            continue
        if SECRET.search(raw):
            raise ValueError(f"Possible credential in {name}. Exclude it or use an in-project agent.")
        total += len(raw)
        if total > LIMIT or len(files) >= 400:
            raise ValueError("Snapshot too large. Use init with your existing coding agent or select a subproject.")
        files[name] = text
    if not files:
        raise ValueError("No eligible project text. In Git projects, stage source files first.")
    return files


def apply_edits(original: dict[str, str], edits: list) -> dict[str, str]:
    if not isinstance(edits, list) or not 1 <= len(edits) <= 90:
        raise ValueError("Expected a bounded set of text edits")
    candidate = dict(original)
    names = {key.casefold(): key for key in original}
    for edit in edits:
        if not isinstance(edit, dict) or set(edit) != {"path", "find", "replace"}:
            raise ValueError("Malformed edit")
        path = edit["path"]
        valid_path(path)
        if names.setdefault(path.casefold(), path) != path:
            raise ValueError(f"Conflicting filename case: {path}")
        if path in original and (is_test(path) or path.startswith("evidence/") and path.endswith(".json")):
            raise ValueError(f"Existing tests and recorded expectations are protected: {path}")
        old, new = edit["find"], edit["replace"]
        if not isinstance(old, str) or not isinstance(new, str) or "\0" in new or SECRET.search(new.encode()):
            raise ValueError(f"Invalid or sensitive replacement in {path}")
        if not old:
            if path in candidate or not new.strip():
                raise ValueError(f"New file must be nonempty and absent: {path}")
            candidate[path] = new
        else:
            source = candidate.get(path, "")
            if source.count(old) != 1:
                if "\r\n" in source and "\r" not in old:
                    old = old.replace("\n", "\r\n")
            if source.count(old) != 1:
                raise ValueError(f"Edit must match exactly once in {path}: {old[:110]!r}")
            if "\r\n" in source and "\r" not in new:
                new = new.replace("\n", "\r\n")
            candidate[path] = source.replace(old, new, 1)
        if not candidate[path].strip():
            raise ValueError(f"Refusing to empty {path}")
    changed = [k for k in candidate if candidate[k] != original.get(k)]
    if not changed or len(changed) > 30 or sum(len(candidate[k].encode()) for k in changed) > 450_000:
        raise ValueError("No effective change or change too large for a snapshot")
    return candidate


def materialize(root: Path, files: dict[str, str]):
    for name, text in files.items():
        target = inside(root, name)
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("xb") as stream:
            stream.write(text.encode("utf-8"))


def difference(original: dict[str, str], candidate: dict[str, str]) -> str:
    result = []
    for name in sorted(candidate):
        if candidate[name] == original.get(name):
            continue
        result.extend(difflib.unified_diff(
            original.get(name, "").splitlines(True), candidate[name].splitlines(True),
            fromfile="a/" + name if name in original else "/dev/null", tofile="b/" + name))
    return "".join(result)


def replace_file(path: Path, data: bytes):
    """Write via a sibling temporary file and preserve existing permissions."""
    path.parent.mkdir(parents=True, exist_ok=True)
    mode = stat.S_IMODE(path.stat().st_mode) if path.exists() else None
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as stream:
        temp = Path(stream.name)
        stream.write(data)
    try:
        if mode is not None:
            temp.chmod(mode)
        os.replace(temp, path)
    finally:
        temp.unlink(missing_ok=True)


def save(path: Path, data):
    replace_file(path, (json.dumps(data, ensure_ascii=False, indent=2) + "\n").encode())


def read(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def current(path: Path):
    if not path.exists():
        return None
    if not path.is_file():
        raise ValueError(f"Expected a regular file: {path.name}")
    return path.read_bytes()


def transfer(root: Path, changes: dict, *, reverse: bool = False):
    """Check all paths before writing, including post-run user changes during undo."""
    before, after = ("after", "before") if reverse else ("before", "after")
    pending = []
    for name, change in changes.items():
        target = inside(root, name)
        data = current(target)
        expected = change[before]
        if data != (None if expected is None else expected.encode("utf-8")):
            raise ValueError(f"Conflict at {name}. Your version is preserved.")
        new = change[after]
        pending.append((target, data, None if new is None else new.encode("utf-8")))
    written = []
    try:
        for target, was, new in pending:
            if current(target) != was:
                raise ValueError(f"Concurrent change at {target.name}")
            if new is None:
                target.unlink()
            else:
                replace_file(target, new)
            written.append((target, was, new))
    except BaseException:
        for target, was, new in reversed(written):
            if current(target) == new:
                if was is None:
                    target.unlink()
                else:
                    replace_file(target, was)
        raise
