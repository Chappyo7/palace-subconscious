"""SessionStart hook CLI — prints the memory-thread prime block to stdout.
Claude Code injects stdout as additionalContext when the hook fires.

Silently swallows exceptions (hook must never block session start) but logs
them to .memory-thread/.last_seen/hook.log for debuggability.
"""
from __future__ import annotations

import sys
from pathlib import Path

# Force UTF-8 on stdout so Unicode in state/current.md doesn't crash on
# Windows cp1252 consoles. Belt-and-suspenders alongside PYTHONIOENCODING.
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

sys.path.insert(0, str(Path(__file__).resolve().parent))

from lib import build_prime_block, log_hook_exception, resolve_project_root  # noqa: E402


def main() -> int:
    root = resolve_project_root()
    try:
        block = build_prime_block(root)
        if block:
            sys.stdout.write(block)
    except Exception as exc:
        log_hook_exception(root, "prime.py", exc)
        return 0  # never block session start
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
