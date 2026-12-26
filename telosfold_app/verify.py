"""Run tests in disposable projects using the Codex workspace sandbox."""
from __future__ import annotations

import os
from pathlib import Path
import re
import shlex
import shutil
import subprocess
import sys
import tempfile

from .agent import child_environment, codex, diagnostic
from .project import is_test, materialize


def python():
    return os.getenv("TELOSFOLD_PYTHON") or sys.executable


def commands(files: list[str]):
    result = []
    for name in sorted(files):
        path = Path(name)
        if path.suffix == ".py" and path.name.startswith("test_"):
            result.append([python(), "-B", "-m", "unittest", "discover", "-s",
                           path.parent.as_posix(), "-p", path.name])
    node = [("./" + p if p.startswith("-") else p) for p in sorted(files)
            if re.search(r"\.(test|spec)\.[cm]?js$", p)]
    if node:
        result.append([shutil.which("node") or "node", "--test", "--test-reporter=tap", *node])
    return result


def extra_command(text: str):
    parts = shlex.split(text)
    if not parts:
        raise ValueError("Empty --check")
    if parts[0] in ("python", "python3"):
        parts[0] = python()
    else:
        parts[0] = shutil.which(parts[0]) or parts[0]
    return parts


def run_test(tree: Path, argv: list[str], timeout: int = 120):
    command = [codex(), "sandbox", "--include-managed-config", "--permission-profile",
               ":workspace", "-C", str(tree), "--", *argv]
    label = shlex.join([Path(argv[0]).name, *argv[1:]])
    try:
        proc = subprocess.run(command, cwd=tree, env=child_environment(), stdin=subprocess.DEVNULL,
                              stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=timeout,
                              creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError(f"Test timeout: {label}") from exc
    output = diagnostic(proc.stdout.decode("utf-8", errors="replace"), tree)
    setup_failure = ("windows sandbox failed", "CreateProcessAsUserW failed", "failed to setup",
                     "sandbox setup failed", "unexpected argument '--permission-profile'")
    if proc.returncode and any(w.lower() in output.lower() for w in setup_failure):
        raise RuntimeError("Test sandbox unavailable. Check Codex and executable access. "
                           "For a Python executable outside the profile set TELOSFOLD_PYTHON. " + output[-500:])
    result = observed(argv, proc.returncode, output)
    # Diagnostics are truncated for feedback, structured evidence must be read whole.
    if argv[-1] in ("telosfold_observer.py", "telosfold_observer.cjs", "telosfold_files.py"):
        if len(proc.stdout) > 65536:
            raise ValueError("Independent observation exceeded 64 KiB.")
        result["observation"] = proc.stdout.decode("utf-8", errors="strict")
    return result


def observed(argv, returncode, output):
    """Parse standard test summaries. An empty or skipped suite supplies no evidence."""
    label = shlex.join([Path(argv[0]).name, *argv[1:]])
    skipped = 0
    if "--test-reporter=tap" in argv:
        passed = re.search(r"^# pass (\d+)", output, re.M)
        failed = re.search(r"^# fail (\d+)", output, re.M)
        count = int(passed[1]) if passed else 0
        failing = int(failed[1]) if failed else 0
        count += failing
        skipped = sum(map(int, re.findall(r"^# (?:skipped|todo|cancelled) (\d+)", output, re.M)))
    elif "unittest" in argv:
        runs = re.search(r"^Ran (\d+) tests?", output, re.M)
        skipped = sum(map(int, re.findall(r"(?:skipped|expected failures)=(\d+)", output)))
        count = max(0, (int(runs[1]) if runs else 0) - skipped)
        failing = int("FAILED (" in output and count > 0 and "Failed to import test module:" not in output)
    else:
        # Only explicit, user-provided --check commands may rely on their exit status.
        count, failing = 1, int(returncode != 0)
    return {"command": label, "exit": returncode, "tail": output[-2400:],
            "executed": count, "skipped": skipped,
            "passed": returncode == 0 and count > 0 and not failing,
            "failed_test": returncode != 0 and failing > 0}


def verify(original: dict[str, str], candidate: dict[str, str], directory: Path,
           checks=(), already=False, executor=run_test):
    additions = {k: v for k, v in candidate.items() if is_test(k) and k not in original}
    feature = commands(list(additions))
    regressions = commands([k for k in original if is_test(k)])
    extra = [extra_command(command) for command in checks]
    if not feature and not extra:
        raise ValueError("Add a regression in tests/test_feature.py or tests/feature.test.cjs.")
    changed_code = any(not is_test(k) and v != original.get(k) and Path(k).suffix.lower() not in
                       {".md", ".txt", ".rst"} for k, v in candidate.items())
    if not already and not changed_code:
        raise ValueError("Only tests or documentation changed. Implement the feature itself.")
    if already and changed_code:
        raise ValueError("A changed implementation needs an actual before and after comparison.")
    # Make each disposable working copy its own sandbox root. Keep it outside the private
    # history tree, whose ancestors can be inaccessible to Node on Windows.
    with (tempfile.TemporaryDirectory(prefix="telosfold-original-", ignore_cleanup_errors=True) as baseline,
          tempfile.TemporaryDirectory(prefix="telosfold-change-", ignore_cleanup_errors=True) as modified):
        base, work = Path(baseline).resolve(), Path(modified).resolve()
        materialize(base, {**original, **additions})
        materialize(work, candidate)
        before = [executor(base, cmd) for cmd in (feature or extra)]
        after = [executor(work, cmd) for cmd in feature + regressions + extra]
    evidence = all(r["passed"] for r in before) if already else any(r["failed_test"] for r in before)
    paired = after[:len(feature)] if feature else after[len(regressions):]
    # A missing or skipped assertion must not turn red into green.
    if any(r.get("skipped", 0) for r in paired):
        evidence = False
    if any(a.get("executed", 0) < b.get("executed", 0) for b, a in zip(before, paired)):
        evidence = False
    ok = evidence and bool(after) and all(r["passed"] for r in after)
    reason = ""
    if not evidence:
        reason = ("Tests do not show the claimed existing capability." if already else
                  "No new check distinguished the original project from the requested capability.")
    if any(not r["passed"] for r in after):
        reason += " Candidate tests failed or ran no checks."
    return {"passed": ok, "reason": reason.strip(), "before": before, "after": after}
