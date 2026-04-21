"""Pure functions backing the palace-subconscious hooks.

Tier 1: build_prime_block — assembles state/current.md + last N lessons for
session-start injection.
Tier 2: check_drift — hashes state/current.md, compares to last-seen snapshot,
returns a unified diff when the body has changed since the previous hook run.

These functions are side-effect-light and fully testable via tmp_path.
"""
from __future__ import annotations

import difflib
import hashlib
from pathlib import Path
from typing import Optional

DEFAULT_MAX_CHARS = 20_000  # ~5k tokens at 4 chars/token
LESSONS_TO_INCLUDE = 5


def _palace_dir(root: Path) -> Path:
    return root / ".palace-context"


def build_prime_block(root: Path, max_chars: int = DEFAULT_MAX_CHARS) -> Optional[str]:
    """Return the Tier 1 priming block as a single string, or None if no palace dir."""
    pc = _palace_dir(root)
    if not pc.is_dir():
        return None

    parts: list[str] = ["<palace-context>"]

    # state/current.md section
    state_file = pc / "state" / "current.md"
    if state_file.is_file():
        body = state_file.read_text(encoding="utf-8", errors="replace")
        parts.append("## state/current.md")
        parts.append(body if body.strip() else "(empty)")

    # lessons/ section — newest first, capped by count and char budget
    lessons_dir = pc / "lessons"
    lesson_files: list[Path] = []
    if lessons_dir.is_dir():
        lesson_files = sorted(
            (f for f in lessons_dir.iterdir() if f.is_file() and f.suffix == ".md"),
            key=lambda p: p.stat().st_mtime,
            reverse=True,
        )[:LESSONS_TO_INCLUDE]

    included = 0
    if lesson_files:
        lesson_section: list[str] = ["## lessons (newest first)"]
        for f in lesson_files:
            entry = f"### {f.name}\n{f.read_text(encoding='utf-8', errors='replace')}"
            # Project the would-be assembled output and check budget
            projected = "\n".join(parts + lesson_section + [entry]) + "\n</palace-context>"
            if len(projected) > max_chars:
                break
            lesson_section.append(entry)
            included += 1
        parts.extend(lesson_section)
        omitted = len(lesson_files) - included
        if omitted > 0:
            parts.append(f"_{omitted} older lessons omitted for budget._")

    parts.append("</palace-context>")
    return "\n".join(parts)


def check_drift(root: Path) -> Optional[str]:
    """Return a drift diff block when state/current.md has changed since last run, else None."""
    pc = _palace_dir(root)
    state_file = pc / "state" / "current.md"
    if not state_file.is_file():
        return None

    # Read with newline="" to suppress automatic CRLF translation, then normalise
    # to LF so hashes are consistent across platforms.
    with state_file.open("r", encoding="utf-8", errors="replace", newline="") as fh:
        raw_text = fh.read()
    current_text = raw_text.replace("\r\n", "\n").replace("\r", "\n")
    current_bytes = current_text.encode("utf-8")
    current_hash = hashlib.sha256(current_bytes).hexdigest()

    last_seen_dir = pc / ".last_seen"
    last_seen_dir.mkdir(exist_ok=True)
    snap = last_seen_dir / "current.md"
    hash_file = last_seen_dir / "hash"

    # First run OR corrupted state (hash present but snapshot missing): seed and exit silently.
    if not snap.is_file():
        snap.write_bytes(current_bytes)
        with hash_file.open("w", encoding="utf-8", newline="") as fh:
            fh.write(current_hash)
        return None

    prior_hash = hash_file.read_text(encoding="utf-8").strip() if hash_file.is_file() else ""
    if prior_hash == current_hash:
        return None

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
        "<palace-drift>\n"
        "STATE DRIFT since your last turn:\n"
        f"{diff_body}\n"
        "</palace-drift>"
    )
