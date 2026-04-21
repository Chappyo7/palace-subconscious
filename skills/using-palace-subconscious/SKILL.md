---
name: using-palace-subconscious
description: Use when the palace-subconscious plugin is installed and a <palace-context> block appeared at session start, OR when the project has a .palace-context/ directory. Teaches when to update state/current.md vs write a lesson file, what each should contain, and how to phrase entries so future sessions can pick up cold.
---

# Using palace-subconscious — state vs lessons discipline

A palace-subconscious is installed when you see `<palace-context>...</palace-context>` at session start OR a `.palace-context/` directory at the project root. Once you see either signal, you are responsible for maintaining it. This skill tells you how.

## The two surfaces

### `state/current.md` — Thread of thought (the WORKING memory)

- **What it is:** A single file describing what is happening in the project right now. Read at session start; diffed against its prior version on every user turn and injected as `<palace-drift>`.
- **When to update:** Every time "what we are doing now" materially shifts. Examples:
  - Finished a feature → update "Where we are" and commit list
  - Started a new thread → update "Pending / open loops"
  - Discovered a non-obvious invariant → add to "Invariants worth remembering"
  - Made a plan together that the next session needs to execute → record the plan outcome here
- **When NOT to update:** Don't rewrite it for small tool calls, successful tests, or routine code changes. State is for *direction and context*, not activity logs. If nothing material has shifted, leave it alone.
- **Tone:** Second person ("we are / you are"), present tense, concrete file paths and commit SHAs when relevant. Write like you are briefing your future self who forgot the last 2 hours.

### `lessons/YYYY-MM-DD-topic.md` — Crystallized memory (the LONG-term memory)

- **What it is:** One file per postmortem. A lesson is written when something surprising, painful, or hard-won happened and you do not want to re-discover it three weeks from now.
- **When to write a lesson:** Triggered by:
  - A bug took more than 30 minutes to track down and the root cause was non-obvious
  - A deploy broke because of an environmental quirk (missing env var, wrong port binding, silent failure)
  - You discovered a pattern in the codebase that is easy to get wrong (auth middleware gotcha, a library's footgun, a rate-limit surprise)
  - The user gave feedback that corrects a whole class of future behavior (not one-off style preferences — those go in CLAUDE.md)
- **When NOT to write a lesson:** Don't write one for every fix. If the code change itself captures the answer (a renamed variable, a new type), the commit message and git blame are enough. Lessons are for the *reasoning and context*, not the diff.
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

## What a good lesson looks like

Structure:

```markdown
# <headline that names the class of problem>

_Date: YYYY-MM-DD · Context: <1-line what triggered this>_

## What happened
Concrete symptom. "X broke. We thought it was Y. It turned out to be Z."

## Why it was non-obvious
Explain what a reasonable-looking-at-the-code person would have assumed,
and why that assumption was wrong.

## The fix
Short. The commit has the diff — this is the one-paragraph explanation.

## How to avoid hitting this again
Concrete rule or check. "Before editing X, always run Y." or "If you see
symptom Z, check file W first."
```

## Workflow integration

1. **At session start**, the plugin's prime hook injects `<palace-context>` with current state + last 5 lessons. **Read it.** Do not ignore it and ask the user "what were we working on?" — that is in the block.
2. **Between turns**, the drift hook injects `<palace-drift>` if state/current.md changed since your last message (including edits the user made directly, or edits you made). Acknowledge material drift in your reply if it affects the current task.
3. **Before ending a major work chunk** (after a merge, deploy, or session-defining conversation), update state/current.md. This is the single highest-leverage moment for the palace — a fresh state file means the next session picks up smoothly.
4. **After solving a hard-won problem**, offer to write a lesson. Do not write it unprompted for trivial fixes.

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
