---
description: Bootstrap a .palace-context/ directory in the current project with a starter state/current.md, empty lessons/, and auto-update .gitignore.
argument-hint: "[optional project description]"
allowed-tools: [Read, Write, Bash, Glob, Grep]
---

# /palace-init — Bootstrap palace subconscious for this project

You are initializing the palace-subconscious state for the user's current project. Run this as a one-time setup when the user installs the plugin or explicitly requests initialization.

## What this does

Creates the following structure at the project root:

```
.palace-context/
├── state/
│   └── current.md       # Thread-of-thought — THE primary memory surface
├── lessons/
│   └── .gitkeep         # Ready for postmortem files named YYYY-MM-DD-topic.md
└── .last_seen/          # Hash snapshot for drift detection (auto-managed)
```

Also appends `.palace-context/.last_seen/` to `.gitignore` (the drift snapshot is per-machine, not shared).

## Procedure

1. **Check if already initialized.** If `.palace-context/state/current.md` exists, tell the user it's already set up and ask if they want to overwrite. Don't blow away existing state silently.

2. **Understand the project.** Before writing the starter state file, gather context:
   - Run `git log --oneline -10` to see recent commits (if it's a git repo)
   - Read `README.md` or `CLAUDE.md` if they exist
   - Run `git status --short` to see the current working-tree state
   - Check the project structure with `Glob "*"` at root
   - If the user passed an argument to `/palace-init`, treat it as a brief project description to include in the starter state

3. **Write `.palace-context/state/current.md`** using the template at `${CLAUDE_PLUGIN_ROOT}/templates/state-current.md` — but fill in the placeholders with what you just discovered. The file must have these sections at minimum:
   - **Session start: READ FIRST** — 2-3 sentences on where the project is right now
   - **Git state** — branch, recent commits, divergence from main
   - **Pending / open loops** — anything in-progress that the next session needs to know
   - **Invariants worth remembering** — non-obvious facts about the codebase (auth patterns, deploy quirks, hidden gotchas)

4. **Create empty `lessons/` dir** with a `.gitkeep` file so it's preserved in git.

5. **Append to `.gitignore`** (create it if missing):
   ```
   # palace-subconscious — per-machine drift snapshot
   .palace-context/.last_seen/
   ```
   Check if the entry already exists before appending; don't duplicate.

6. **Verify install.** Run `python "${CLAUDE_PLUGIN_ROOT}/scripts/prime.py"` from the project root to confirm the prime hook produces a `<palace-context>` block with the new state.

7. **Report to user** what was created, and suggest they test by:
   - Starting a new Claude Code session in the project (the `<palace-context>` block appears at session start)
   - Editing `state/current.md` and sending a message (the `<palace-drift>` diff appears on next user-prompt)

## What NOT to do

- Never overwrite an existing `state/current.md` without explicit confirmation
- Never commit `.last_seen/` to git — it's per-machine state
- Never write secrets (API keys, tokens, passwords) into `state/current.md` — this file is designed to be committed and shared
- Don't add boilerplate or generic "project overview" content — the starter state should be specific to THIS project (recent commits, actual branch, real pending work), or empty with a comment saying "Claude will fill this in as work progresses"

## Philosophy (mention briefly to user)

State is the "working memory" updated every turn when work materially shifts.
Lessons are the "crystallized memory" — one file per postmortem, written after something surprising or painful happens. Both get auto-primed at session start; state changes get diffed into every user-prompt context so Claude sees what's moved since the last turn.
