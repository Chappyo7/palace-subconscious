"""Tests for lib.py — the pure functions backing all memory-thread hooks.

Run from the plugin root:
    pytest -v
"""
from __future__ import annotations

import os
import time
from pathlib import Path

import lib


# ─── build_prime_block ──────────────────────────────────────────────────────

def test_prime_returns_none_when_no_storage_dir(tmp_path: Path) -> None:
    """No .memory-thread/ → hook emits nothing (not even empty tags)."""
    assert lib.build_prime_block(tmp_path) is None


def test_prime_emits_state_only(tmp_path: Path) -> None:
    """State file with content but no lessons → state section, no lessons section."""
    state_path = tmp_path / ".memory-thread" / "state" / "current.md"
    state_path.parent.mkdir(parents=True)
    state_path.write_text("# Thread\n\nwe are mid-auth-refactor", encoding="utf-8")

    out = lib.build_prime_block(tmp_path, include_git=False)
    assert out is not None
    assert "<memory-thread>" in out and "</memory-thread>" in out
    assert "## state/current.md" in out
    assert "mid-auth-refactor" in out
    assert "## lessons" not in out


def test_prime_includes_lessons_newest_first(tmp_path: Path) -> None:
    """Lessons directory → included in prime, sorted newest-first by mtime."""
    sd = tmp_path / ".memory-thread"
    (sd / "state").mkdir(parents=True)
    (sd / "state" / "current.md").write_text("state", encoding="utf-8")
    ld = sd / "lessons"
    ld.mkdir()

    # Write two lessons; force older mtime on the first.
    old = ld / "2024-01-01-old.md"
    old.write_text("old lesson content", encoding="utf-8")
    old_time = time.time() - 86_400  # 1 day ago
    os.utime(old, (old_time, old_time))

    new = ld / "2026-04-21-new.md"
    new.write_text("new lesson content", encoding="utf-8")

    out = lib.build_prime_block(tmp_path, include_git=False)
    assert out is not None
    # Newest should appear before oldest in the output.
    assert out.index("2026-04-21-new.md") < out.index("2024-01-01-old.md")


def test_prime_respects_char_budget(tmp_path: Path) -> None:
    """When lessons would overflow max_chars, trailing ones get omitted with a note."""
    sd = tmp_path / ".memory-thread"
    (sd / "state").mkdir(parents=True)
    (sd / "state" / "current.md").write_text("state", encoding="utf-8")
    ld = sd / "lessons"
    ld.mkdir()

    # Three big lessons (~1500 chars each) with decreasing mtimes. Budget of
    # 3000 chars should admit maybe 2 and omit the third.
    for i, name in enumerate(["2026-01-01-a.md", "2025-01-01-b.md", "2024-01-01-c.md"]):
        p = ld / name
        p.write_text("x" * 1500, encoding="utf-8")
        t = time.time() - i * 86_400
        os.utime(p, (t, t))

    out = lib.build_prime_block(tmp_path, max_chars=3000, include_git=False)
    assert out is not None
    assert "older lessons omitted for budget" in out


def test_prime_injects_git_state_when_repo_present(tmp_path: Path) -> None:
    """If the project is a git repo, prime includes a 'git snapshot' section."""
    sd = tmp_path / ".memory-thread"
    (sd / "state").mkdir(parents=True)
    (sd / "state" / "current.md").write_text("state", encoding="utf-8")

    # Minimal git repo
    import subprocess
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    subprocess.run(["git", "config", "user.email", "t@t.test"], cwd=tmp_path, check=True)
    subprocess.run(["git", "config", "user.name", "Tester"], cwd=tmp_path, check=True)
    (tmp_path / "dummy").write_text("x", encoding="utf-8")
    subprocess.run(["git", "add", "."], cwd=tmp_path, check=True)
    subprocess.run(
        ["git", "commit", "-q", "-m", "init"], cwd=tmp_path, check=True,
    )

    out = lib.build_prime_block(tmp_path, include_git=True)
    assert out is not None
    assert "git snapshot" in out
    assert "branch:" in out


def test_prime_skips_git_when_not_repo(tmp_path: Path) -> None:
    """No .git/ → no git section, just state."""
    sd = tmp_path / ".memory-thread"
    (sd / "state").mkdir(parents=True)
    (sd / "state" / "current.md").write_text("state", encoding="utf-8")

    out = lib.build_prime_block(tmp_path, include_git=True)
    assert out is not None
    assert "git snapshot" not in out


# ─── check_drift ────────────────────────────────────────────────────────────

def test_drift_returns_none_when_no_state_file(tmp_path: Path) -> None:
    assert lib.check_drift(tmp_path) is None


def test_drift_seeds_silently_on_first_run(tmp_path: Path) -> None:
    """First invocation should write snapshot + hash but emit no output."""
    sd = tmp_path / ".memory-thread" / "state"
    sd.mkdir(parents=True)
    sf = sd / "current.md"
    sf.write_text("initial", encoding="utf-8")

    out = lib.check_drift(tmp_path)
    assert out is None
    snap = tmp_path / ".memory-thread" / ".last_seen" / "current.md"
    hash_file = tmp_path / ".memory-thread" / ".last_seen" / "hash"
    assert snap.is_file() and hash_file.is_file()


def test_drift_emits_diff_when_state_changes(tmp_path: Path) -> None:
    sd = tmp_path / ".memory-thread" / "state"
    sd.mkdir(parents=True)
    sf = sd / "current.md"
    sf.write_text("line one\nline two\n", encoding="utf-8")
    lib.check_drift(tmp_path)  # seed

    sf.write_text("line one\nline TWO CHANGED\n", encoding="utf-8")
    out = lib.check_drift(tmp_path)
    assert out is not None
    assert "<memory-thread-drift>" in out
    assert "-line two" in out
    assert "+line TWO CHANGED" in out


def test_drift_none_when_content_unchanged_and_recent(tmp_path: Path) -> None:
    sd = tmp_path / ".memory-thread" / "state"
    sd.mkdir(parents=True)
    sf = sd / "current.md"
    sf.write_text("stable", encoding="utf-8")
    lib.check_drift(tmp_path)  # seed
    # Second call — same content, recent mtime → no output.
    assert lib.check_drift(tmp_path) is None


def test_drift_stale_warning_when_old_and_unchanged(tmp_path: Path) -> None:
    sd = tmp_path / ".memory-thread" / "state"
    sd.mkdir(parents=True)
    sf = sd / "current.md"
    sf.write_text("stale", encoding="utf-8")
    lib.check_drift(tmp_path)  # seed

    # Backdate mtime to 10 days ago.
    old_ts = time.time() - 10 * 86_400
    os.utime(sf, (old_ts, old_ts))

    out = lib.check_drift(tmp_path, stale_days=7)
    assert out is not None
    assert "may be stale" in out
    assert "<memory-thread-drift>" in out


# ─── build_finalize_block ───────────────────────────────────────────────────

def test_finalize_stop_produces_block() -> None:
    out = lib.build_finalize_block("stop")
    assert out is not None
    assert 'trigger="stop"' in out
    assert "state/current.md" in out


def test_finalize_precompact_produces_urgent_block() -> None:
    out = lib.build_finalize_block("precompact")
    assert out is not None
    assert 'trigger="precompact"' in out
    # Precompact message mentions LAST CHANCE / compaction
    assert "LAST CHANCE" in out


def test_finalize_unknown_trigger_returns_none() -> None:
    assert lib.build_finalize_block("bogus") is None
    assert lib.build_finalize_block("") is None


# ─── log_hook_exception ─────────────────────────────────────────────────────

def test_log_hook_exception_writes_to_hook_log(tmp_path: Path) -> None:
    sd = tmp_path / ".memory-thread"
    sd.mkdir()
    try:
        raise ValueError("synthetic")
    except ValueError as exc:
        lib.log_hook_exception(tmp_path, "test.py", exc)

    log_path = sd / ".last_seen" / "hook.log"
    assert log_path.is_file()
    body = log_path.read_text(encoding="utf-8")
    assert "synthetic" in body
    assert "test.py" in body


def test_log_hook_exception_never_raises(tmp_path: Path) -> None:
    """Even if the log path is unwritable (e.g. root doesn't exist), we swallow."""
    # Pass a root that can't be written to — ensure no exception escapes.
    bad = tmp_path / "does" / "not" / "exist"
    try:
        lib.log_hook_exception(bad, "x", RuntimeError("y"))
    except Exception as exc:  # pragma: no cover — this is the assertion
        raise AssertionError(f"log_hook_exception raised: {exc}")
