"""Pure functions backing the memory-thread hooks.

SessionStart (prime): assembles state/current.md + last N lessons +
optional git state snapshot into a <memory-thread> block.

UserPromptSubmit (drift): hashes state/current.md, compares to last-seen
snapshot, returns a unified diff in a <memory-thread-drift> block when it
has changed since the previous hook run. Prepends a staleness warning
when the file hasn't been touched in STATE_STALE_DAYS.

Stop + PreCompact (finalize): inject a one-line nudge telling Claude to
update state/current.md before the session closes / is compacted.

All I/O is routed through helpers so the pure logic is fully testable via
tmp_path pytest fixtures.
"""
from __future__ import annotations

import difflib
import hashlib
import os
import subprocess
import time
import traceback
from pathlib import Path
from typing import Optional

# ─── Tuning knobs ───────────────────────────────────────────────────────────

STORAGE_DIR_NAME = ".memory-thread"
PRIME_TAG = "memory-thread"
DRIFT_TAG = "memory-thread-drift"
FINALIZE_TAG = "memory-thread-finalize"
DEFAULT_MAX_CHARS = 20_000      # ~5k tokens at 4 chars/token
LESSONS_TO_INCLUDE = 5
STATE_STALE_DAYS = 7            # Drift hook warns when state/current.md is older
GIT_LOG_ENTRIES = 5             # Lines of git log --oneline included in prime


# ─── Path helpers ───────────────────────────────────────────────────────────

def storage_dir(root: Path) -> Path:
    return root / STORAGE_DIR_NAME


def state_file(root: Path) -> Path:
    return storage_dir(root) / "state" / "current.md"


def lessons_dir(root: Path) -> Path:
    return storage_dir(root) / "lessons"


def last_seen_dir(root: Path) -> Path:
    return storage_dir(root) / ".last_seen"


# ─── Exception logging (never raises; best-effort only) ─────────────────────

def log_hook_exception(root: Path, script_name: str, exc: BaseException) -> None:
    """Append an exception traceback to .last_seen/hook.log.

    Callers must wrap any I/O error from THIS function in try/except — hooks
    must never block the session, even when their own logging fails.
    """
    try:
        ls = last_seen_dir(root)
        ls.mkdir(parents=True, exist_ok=True)
        log_path = ls / "hook.log"
        ts = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime())
        tb = "".join(traceback.format_exception(type(exc), exc, exc.__traceback__))
        entry = f"\n[{ts}] {script_name}\n{tb}\n"
        with log_path.open("a", encoding="utf-8", errors="replace") as fh:
            fh.write(entry)
    except Exception:
        pass  # last resort — never block the session


# ─── Git state snapshot (cheap signal for prime) ────────────────────────────

def _git_state(root: Path) -> Optional[str]:
    """Return a short markdown block with branch + recent commits + dirty
    files, or None if the root isn't a git repo or git is unavailable.
    """
    if not (root / ".git").exists():
        return None

    try:
        branch_proc = subprocess.run(
            ["git", "-C", str(root), "rev-parse", "--abbrev-ref", "HEAD"],
            capture_output=True, text=True, timeout=2,
        )
        if branch_proc.returncode != 0:
            return None
        branch = branch_proc.stdout.strip()

        log_proc = subprocess.run(
            ["git", "-C", str(root), "log", "--oneline", f"-{GIT_LOG_ENTRIES}"],
            capture_output=True, text=True, timeout=2,
        )
        log_lines = log_proc.stdout.strip() if log_proc.returncode == 0 else ""

        status_proc = subprocess.run(
            ["git", "-C", str(root), "status", "--short"],
            capture_output=True, text=True, timeout=2,
        )
        status_lines = status_proc.stdout.strip() if status_proc.returncode == 0 else ""
    except (OSError, subprocess.TimeoutExpired):
        return None

    parts = [f"**branch:** `{branch}`"]
    if log_lines:
        parts.append("**recent commits:**\n```\n" + log_lines + "\n```")
    if status_lines:
        parts.append(
            f"**dirty ({len(status_lines.splitlines())} files):**\n"
            "```\n" + status_lines + "\n```"
        )
    else:
        parts.append("_working tree clean_")
    return "\n\n".join(parts)


# ─── Tier 1 — session-start prime ───────────────────────────────────────────

def build_prime_block(
    root: Path,
    max_chars: int = DEFAULT_MAX_CHARS,
    include_git: bool = True,
) -> Optional[str]:
    """Return the SessionStart priming block, or None if no storage dir."""
    sd = storage_dir(root)
    if not sd.is_dir():
        return None

    parts: list[str] = [f"<{PRIME_TAG}>"]

    # state/current.md section
    sf = state_file(root)
    if sf.is_file():
        body = sf.read_text(encoding="utf-8", errors="replace")
        parts.append("## state/current.md")
        parts.append(body if body.strip() else "(empty)")

    # Optional: live git state snapshot
    if include_git:
        gs = _git_state(root)
        if gs:
            parts.append("## git snapshot (live, at session start)")
            parts.append(gs)

    # lessons/ section — newest first, capped by count and char budget
    ld = lessons_dir(root)
    lesson_files: list[Path] = []
    if ld.is_dir():
        lesson_files = sorted(
            (f for f in ld.iterdir() if f.is_file() and f.suffix == ".md"),
            key=lambda p: p.stat().st_mtime,
            reverse=True,
        )[:LESSONS_TO_INCLUDE]

    included = 0
    if lesson_files:
        lesson_section: list[str] = ["## lessons (newest first)"]
        for f in lesson_files:
            entry = f"### {f.name}\n{f.read_text(encoding='utf-8', errors='replace')}"
            projected = (
                "\n".join(parts + lesson_section + [entry])
                + f"\n</{PRIME_TAG}>"
            )
            if len(projected) > max_chars:
                break
            lesson_section.append(entry)
            included += 1
        parts.extend(lesson_section)
        omitted = len(lesson_files) - included
        if omitted > 0:
            parts.append(f"_{omitted} older lessons omitted for budget._")

    parts.append(f"</{PRIME_TAG}>")
    return "\n".join(parts)


# ─── Tier 2 — between-turn drift ────────────────────────────────────────────

def _days_since_mtime(path: Path) -> float:
    return max(0.0, (time.time() - path.stat().st_mtime) / 86400.0)


def check_drift(
    root: Path,
    stale_days: int = STATE_STALE_DAYS,
) -> Optional[str]:
    """Return a drift diff block when state/current.md has changed since last
    run, else None. Prepends a staleness warning when the file is older than
    `stale_days`.
    """
    sf = state_file(root)
    if not sf.is_file():
        return None

    # Read + normalise line endings so hashes are platform-stable.
    with sf.open("r", encoding="utf-8", errors="replace", newline="") as fh:
        raw_text = fh.read()
    current_text = raw_text.replace("\r\n", "\n").replace("\r", "\n")
    current_bytes = current_text.encode("utf-8")
    current_hash = hashlib.sha256(current_bytes).hexdigest()

    ls = last_seen_dir(root)
    ls.mkdir(exist_ok=True)
    snap = ls / "current.md"
    hash_file = ls / "hash"

    # First run or corrupted state: seed snapshot and exit silently.
    if not snap.is_file():
        snap.write_bytes(current_bytes)
        with hash_file.open("w", encoding="utf-8", newline="") as fh:
            fh.write(current_hash)
        return None

    prior_hash = hash_file.read_text(encoding="utf-8").strip() if hash_file.is_file() else ""

    # No content change — but still check for staleness.
    if prior_hash == current_hash:
        age_days = _days_since_mtime(sf)
        if age_days >= stale_days:
            return (
                f"<{DRIFT_TAG}>\n"
                f"⚠️ state/current.md is {age_days:.0f} days old and may be stale. "
                "Verify against current reality before relying on it.\n"
                f"</{DRIFT_TAG}>"
            )
        return None

    # Content change — build the drift block.
    with snap.open("r", encoding="utf-8", errors="replace", newline="") as fh:
        prior_raw = fh.read()
    prior_text = prior_raw.replace("\r\n", "\n").replace("\r", "\n")
    diff_lines = difflib.unified_diff(
        prior_text.splitlines(keepends=True),
        current_text.splitlines(keepends=True),
        fromfile="state/current.md (last turn)",
        tofile="state/current.md (now)",
        n=3,
    )
    diff_body = "".join(diff_lines).rstrip()

    # Update snapshot + hash for next turn
    snap.write_bytes(current_bytes)
    hash_file.write_text(current_hash, encoding="utf-8", newline="")

    return (
        f"<{DRIFT_TAG}>\n"
        "STATE DRIFT since your last turn:\n"
        f"{diff_body}\n"
        f"</{DRIFT_TAG}>"
    )


# ─── Tier 3 — Stop / PreCompact finalize nudge ──────────────────────────────

STOP_MESSAGE = (
    "Session is ending. If meaningful work happened this session — "
    "shipped a feature, hit a new blocker, made a decision — update "
    f"`{STORAGE_DIR_NAME}/state/current.md` now so the next session "
    "starts fresh. Skip if nothing material shifted."
)

PRECOMPACT_MESSAGE = (
    "Context is about to compact. This is the LAST CHANCE to capture "
    f"where we are into `{STORAGE_DIR_NAME}/state/current.md` before "
    "conversation detail is lost. Update: Where we are · Git state · "
    "Pending / open loops · any new Invariants. Do it NOW, then let "
    "the compaction proceed."
)


def build_finalize_block(trigger: str) -> Optional[str]:
    """Return the nudge for Stop or PreCompact events.

    `trigger` is 'stop' or 'precompact'; anything else returns None.
    """
    if trigger == "stop":
        body = STOP_MESSAGE
    elif trigger == "precompact":
        body = PRECOMPACT_MESSAGE
    else:
        return None
    return f"<{FINALIZE_TAG} trigger=\"{trigger}\">\n{body}\n</{FINALIZE_TAG}>"


# ─── Shared helpers used by CLI wrappers ────────────────────────────────────

def resolve_project_root() -> Path:
    """Claude Code sets CLAUDE_PROJECT_DIR; fall back to cwd for manual runs."""
    env_dir = os.environ.get("CLAUDE_PROJECT_DIR")
    if env_dir:
        return Path(env_dir)
    return Path.cwd()
