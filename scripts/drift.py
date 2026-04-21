"""UserPromptSubmit hook CLI — prints state drift diff to stdout when
state/current.md has changed since the last run. Also emits a staleness
warning when the file hasn't been touched in STATE_STALE_DAYS.

Silently swallows exceptions (hook must never block a user prompt) but logs
them to .memory-thread/.last_seen/hook.log for debuggability.
"""
from __future__ import annotations

import sys
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

sys.path.insert(0, str(Path(__file__).resolve().parent))

from lib import check_drift, log_hook_exception, resolve_project_root  # noqa: E402


def main() -> int:
    root = resolve_project_root()
    try:
        block = check_drift(root)
        if block:
            sys.stdout.write(block)
    except Exception as exc:
        log_hook_exception(root, "drift.py", exc)
        return 0  # never block user prompt
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
