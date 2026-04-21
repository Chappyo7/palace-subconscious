---
name: using-memory-thread
description: Use when the memory-thread plugin is installed and a <memory-thread> block appeared at session start, OR when the project has a .memory-thread/ directory. Teaches when to update state/current.md vs write a lesson file, how to respond to Stop / PreCompact nudges, and how to phrase entries so future sessions pick up cold.
---

# Using memory-thread — state vs lessons discipline

memory-thread is installed when you see `<memory-thread>...</memory-thread>` at session start, OR a `.memory-thread/` directory at the project root. Once you see either signal, you are responsible for maintaining it. This skill tells you how.

## The two surfaces

### `state/current.md` — Thread of thought (WORKING memory)

- **What it is:** A single file describing what is happening in the project right now. Read at session start; diffed against its prior version on every user turn and injected as `<memory-thread-drift>`.
- **When to update:** Every time "what we are doing now" materially shifts. Examples:
  - Finished a feature → update "Where we are" and commit list
  - Started a new thread → update "Pending / open loops"
  - Discovered a non-obvious invariant → add to "Invariants worth remembering"
  - Made a plan together that the next session needs to execute → record the plan outcome here
- **When NOT to update:** Don't rewrite it for small tool calls, successful tests, or routine code changes. State is for *direction and context*, not activity logs. If nothing material has shifted, leave it alone.
- **Tone:** Second person ("we are / you are"), present tense, concrete file paths and commit SHAs when relevant. Write like you are briefing your future self who forgot the last 2 hours.

### `lessons/YYYY-MM-DD-topic.md` — Crystallized memory (LONG-term memory)

- **What it is:** One file per postmortem. A lesson is written when something surprising, painful, or hard-won happened and you do not want to re-discover it three weeks from now.
- **When to write a lesson:** Triggered by:
  - A bug took more than 30 minutes to track down and the root cause was non-obvious
  - A deploy broke because of an environmental quirk (missing env var, wrong port binding, silent failure)
  - You discovered a pattern in the codebase that is easy to get wrong (auth middleware gotcha, a library's footgun, a rate-limit surprise)
  - The user gave feedback that corrects a whole class of future behavior (not one-off style preferences — those go in CLAUDE.md)
- **How to write one:** Ask the user to run `/remember [topic]`, or offer to run it yourself when you spot a lesson-worthy moment. The command walks through the full structure.
- **Naming:** `YYYY-MM-DD-short-topic.md`. Date first so chronological sort is natural. Topic in kebab-case.

## What a good state/current.md looks like

Structure (keep these headings, adapt content):

```markdown
# Current Thread of Thought

_Last updated: YYYY-MM-DD by Claude Code._

## ☀️ Session start: READ FIRST

**Where we are:** 2-3 sentences. Specific. Include branch name, what shipped,
what broke.

**What's working right now (demo-ready):**
- ...bullets of capabilities the user can exercise today...

**What's NOT live / deferred:**
- ...bullets of known-deferred scope...

## Git state

- **Branch:** `<name>` — pushed / local
- **Latest commits (newest first):**
  - `<sha>` one-line summary
  - ...

## Pending / open loops

1. **Name of loop** — what's blocking it, link to plan if any.
2. ...

## Invariants worth remembering

- **Gotcha 1** — why it matters, how to avoid.
- ...
```

**Do NOT:**
- Treat it as an append-only log. Rewrite stale sections. If "Pending" item #3 got shipped, delete it and mention the commit in "Latest commits".
- Drop secrets in here — this file is designed to be committed.
- Write narrative prose. Structured bullets + short phrases beat paragraphs. Future-you scans it in 20 seconds.

## Hook events you will see

### `<memory-thread>` — at session start
Full prime: state/current.md + last 5 lessons + a live git snapshot (branch, recent commits, dirty files). **Read this first.** Do not ignore it and ask the user "what were we working on?" — that's in the block.

### `<memory-thread-drift>` — between turns when state changes
Unified diff showing what moved in state/current.md since your last message (including edits the user made directly or you made last turn). Acknowledge material drift in your reply if it affects the current task.

### `<memory-thread-drift>` — stale warning when state is old
If no change happened but the file hasn't been touched in a week, you'll see `⚠️ state/current.md is N days old and may be stale.` In that case, **verify against current reality** (git log, recent commits, what's actually running) before relying on the state file, and offer to update it if it's drifted from truth.

### `<memory-thread-finalize trigger="stop">` — session about to end
Nudge to update state/current.md before closing. If meaningful work happened this session, **update it now**: where we are, git state, pending / open loops, new invariants. Skip the update only if nothing material shifted.

### `<memory-thread-finalize trigger="precompact">` — context about to compact
URGENT nudge. Compaction will drop conversation detail. This is the LAST CHANCE to capture what happened this session into state/current.md. **Stop what you're doing**, update state, then let compaction proceed.

## Workflow integration

1. **At session start** — read the `<memory-thread>` block. Do not ignore it.
2. **Between turns** — acknowledge material `<memory-thread-drift>` in your reply when it affects the current task.
3. **On `<memory-thread-finalize>`** — update state/current.md immediately if meaningful work happened. Precompact is non-negotiable; Stop is a soft reminder.
4. **After solving a hard-won problem** — offer to run `/remember`. Don't run it unprompted for trivial fixes.
5. **When state is flagged stale** — verify against git + current code before trusting it.

## Quick self-check before writing

- "Would a Claude session starting fresh tomorrow understand this without asking the user?" → If no, add more context.
- "Am I writing this because it was genuinely surprising, or because I want to document everything?" → Only the former deserves a lesson file.
- "Is this a durable rule for the project, or a one-off preference?" → Project-wide rules go in CLAUDE.md, project state goes in state/current.md, specific incidents go in lessons/.

## Relationship to other memory surfaces

| Surface | Scope | When to use |
|---|---|---|
| CLAUDE.md | Durable project rules, coding conventions | User-authored guardrails |
| state/current.md | What we are doing right now, for THIS session | You update it; it decays |
| lessons/*.md | Hard-won incidents with non-obvious lessons | You write one when it hurts |
| Plans | Multi-step implementation work | Use superpowers:writing-plans if available |
| Todo list | In-session tracking | Lives in this conversation only |

If you are unsure whether something belongs in state vs a lesson: ask yourself "is this still true in 6 weeks?" If yes, lesson. If it will be stale by Thursday, state.
