"""Stop + PreCompact hook CLI — prints a nudge telling Claude to update
state/current.md before the session closes or compacts.

Invoked with `--trigger=stop` from the Stop hook and `--trigger=precompact`
from the PreCompact hook. The two events get different messages: Stop is
a gentle reminder, PreCompact is urgent (context is about to disappear).

Silently swallows exceptions but logs them to .memory-thread/.last_seen/hook.log.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

sys.path.insert(0, str(Path(__file__).resolve().parent))

from lib import build_finalize_block, log_hook_exception, resolve_project_root  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--trigger",
        choices=["stop", "precompact"],
        required=True,
        help="Which hook event is firing — 'stop' or 'precompact'.",
    )
    args = parser.parse_args()

    root = resolve_project_root()
    try:
        # Only emit the nudge when a storage dir actually exists — otherwise
        # the user hasn't initialized memory-thread for this project and we
        # shouldn't spam irrelevant reminders.
        from lib import storage_dir
        if not storage_dir(root).is_dir():
            return 0
        block = build_finalize_block(args.trigger)
        if block:
            sys.stdout.write(block)
    except Exception as exc:
        log_hook_exception(root, f"finalize.py --trigger={args.trigger}", exc)
        return 0
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
