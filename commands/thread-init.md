---
description: Bootstrap a .memory-thread/ directory in the current project with a starter state/current.md, empty lessons/, and auto-update .gitignore.
argument-hint: "[optional one-line project description]"
allowed-tools: [Read, Write, Bash, Glob, Grep]
---

# /thread-init — Bootstrap memory-thread for this project

You are initializing the memory-thread state for the user's current project. Run this as a one-time setup when the user installs the plugin or explicitly requests initialization.

## What this does

Creates the following structure at the project root:

```
.memory-thread/
├── state/
│   └── current.md       # Thread-of-thought — THE primary memory surface
├── lessons/
│   └── .gitkeep         # Ready for postmortem files named YYYY-MM-DD-topic.md
└── .last_seen/          # Hash snapshots + hook.log (auto-managed, gitignored)
```

Also appends `.memory-thread/.last_seen/` to `.gitignore` (per-machine drift state should never be shared).

## Procedure

1. **Check if already initialized.** If `.memory-thread/state/current.md` exists, tell the user it's already set up and ask if they want to overwrite. Don't blow away existing state silently. If a legacy `.palace-context/` directory exists from a pre-rename install, offer to migrate it via `git mv .palace-context .memory-thread`.

2. **Understand the project.** Before writing the starter state file, gather real context:
   - Run `git log --oneline -10` to see recent commits (if it's a git repo)
   - Read `README.md` or `CLAUDE.md` if they exist
   - Run `git status --short` to see the current working-tree state
   - Run `git rev-parse --abbrev-ref HEAD` for the branch name
   - Check the project structure with `Glob "*"` at root
   - If the user passed an argument to `/thread-init`, treat it as a brief project description to include in the starter state

3. **Write `.memory-thread/state/current.md`** using the template at `${CLAUDE_PLUGIN_ROOT}/templates/state-current.md` — but replace the `{{PLACEHOLDER}}` tokens with what you just discovered. The file must have these sections at minimum:
   - **Session start: READ FIRST** — 2-3 sentences on where the project is right now
   - **Git state** — branch, recent commits, divergence from main
   - **Pending / open loops** — anything in-progress that the next session needs to know
   - **Invariants worth remembering** — non-obvious facts about the codebase (auth patterns, deploy quirks, hidden gotchas)

4. **Create empty `lessons/` dir** with a `.gitkeep` file so git preserves it.

5. **Append to `.gitignore`** (create it if missing):
   ```
   # memory-thread — per-machine drift snapshot + hook logs
   .memory-thread/.last_seen/
   ```
   Check if the entry already exists before appending; don't duplicate.

6. **Verify install.** Run `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/prime.py"` (or `python` as fallback) from the project root to confirm the prime hook produces a `<memory-thread>` block with the new state + git snapshot.

7. **Report to user** what was created and suggest they test by:
   - Starting a new Claude Code session in the project (the `<memory-thread>` block appears at session start)
   - Editing `state/current.md` and sending a message (the `<memory-thread-drift>` diff appears on next user-prompt)

## What NOT to do

- Never overwrite an existing `state/current.md` without explicit confirmation
- Never commit `.last_seen/` to git — it's per-machine state + may contain hook error traces with local paths
- Never write secrets (API keys, tokens, passwords) into `state/current.md` — this file is designed to be committed and shared
- Don't add boilerplate or generic "project overview" content — the starter state should be specific to THIS project (recent commits, actual branch, real pending work), or empty with a comment saying "Claude will fill this in as work progresses"

## Philosophy (mention briefly to user)

State is the **working memory** — updated every turn when work materially shifts, rewritten (not appended) so it stays under ~200 lines.

Lessons are the **crystallized memory** — one file per postmortem, written when something surprising or painful happens and you don't want to re-discover it three weeks from now.

Both get auto-primed at session start. State changes get diffed into every user-prompt so Claude sees what's moved since the last turn. Stop + PreCompact hooks nudge you to update state before the session closes.
