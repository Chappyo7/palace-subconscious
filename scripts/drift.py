"""Tier 2 hook CLI — prints state drift to stdout when state/current.md changed
since the last run. Claude Code injects stdout into the user-prompt context.

Resolves the user's project directory via CLAUDE_PROJECT_DIR (set by Claude
Code when invoking hooks), falling back to the current working directory.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

# Force UTF-8 on stdout so Unicode in state/current.md doesn't crash the hook
# on Windows (default cp1252). The hook command also sets PYTHONIOENCODING=utf-8;
# this is belt-and-suspenders for direct invocation.
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

# Plugin ships lib.py next to this file.
sys.path.insert(0, str(Path(__file__).resolve().parent))

from lib import check_drift  # noqa: E402


def project_root() -> Path:
    """Resolve the user's project directory.

    Claude Code sets CLAUDE_PROJECT_DIR to the current project root when
    invoking hooks. When running the script directly (e.g. manual testing),
    fall back to the shell's CWD.
    """
    env_dir = os.environ.get("CLAUDE_PROJECT_DIR")
    if env_dir:
        return Path(env_dir)
    return Path.cwd()


def main() -> int:
    try:
        block = check_drift(project_root())
        if block:
            sys.stdout.write(block)
    except Exception:
        return 0  # never block a user prompt
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
