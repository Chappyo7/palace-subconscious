---
description: Write a lesson file capturing a hard-won insight from the current conversation. Use after solving a non-obvious bug, uncovering a gotcha, or reaching a durable realization.
argument-hint: "[short topic — e.g. 'db-migration-race', 'auth-middleware-loop']"
allowed-tools: [Read, Write, Bash, Grep]
---

# /remember — Crystallize a lesson from this session

You are capturing a hard-won insight from the current conversation into a dated lesson file under `.memory-thread/lessons/`. Lessons are the long-term memory of the project — write them only when there's something genuinely worth remembering, not for every fix.

## When the user invokes this

They've just solved a non-obvious problem or discovered something that took effort to uncover, and they want future sessions to benefit. Your job is to turn the conversation's reasoning into a durable, scannable lesson file.

## Procedure

1. **Verify the storage dir exists.** If `.memory-thread/lessons/` doesn't exist, tell the user to run `/thread-init` first and stop.

2. **Pick a topic slug.** If the user passed an argument (e.g. `/remember db-migration-race`), use it as the topic. Otherwise, propose 2-3 kebab-case topic options based on what the conversation was about and ask the user to pick one. Keep it short: 2-5 words max.

3. **Pick the date.** Always use today's date in `YYYY-MM-DD` format. Get it from `date +%Y-%m-%d` if unsure.

4. **Pick the filename.** Format: `.memory-thread/lessons/YYYY-MM-DD-<topic>.md`. If that filename already exists, append a suffix: `-02`, `-03`, etc.

5. **Summarize the lesson.** Read back through the current conversation and extract:
   - **Symptom** — what was the surface-level problem?
   - **Hidden cause** — what was actually wrong that wasn't obvious?
   - **Why it was non-obvious** — what assumption would a reasonable reader have made?
   - **The fix** — the actual change, briefly. The commit has the diff; this is the one-paragraph why.
   - **How to avoid hitting this again** — a concrete rule or check a future session can apply.

6. **Write the lesson file** using this structure:

```markdown
# <headline that names the class of problem>

_Date: YYYY-MM-DD · Context: <1-line what triggered this>_

## What happened
Concrete symptom in 2-4 sentences.

## Why it was non-obvious
What a reasonable-looking-at-the-code person would have assumed,
and why that assumption was wrong.

## The fix
Short paragraph. The commit has the diff — this is the *reasoning*.

## How to avoid hitting this again
Concrete rule or check. E.g., "Before editing X, always run Y."
or "If you see symptom Z, check file W first."
```

7. **Tell the user** which file you wrote and what the headline is. Suggest they `git add` + commit it alongside the fix so the lesson ships with the diff.

## What NOT to do

- **Don't write a lesson for every fix.** If the code change itself explains the answer (a renamed variable, a new type, a flag flip), the commit message is enough. Lessons are for incidents where the *reasoning* is the valuable part.
- **Don't include literal code diffs** — those live in git. Lessons are prose about why, not what.
- **Don't write multiple lessons in one invocation** — one `/remember` call produces one file. If the session had two distinct hard-won insights, the user can invoke `/remember` twice.
- **Don't make up details.** Everything in the lesson must come from the actual conversation. If you don't have enough context to fill a section meaningfully, ask the user a clarifying question instead of hallucinating.

## Heuristic: is this lesson-worthy?

Ask yourself: "Would a fresh Claude session in 6 weeks, hitting a similar symptom, be saved hours by reading this?"

- If yes → write the lesson.
- If "it would only save 10 minutes of grepping" → probably just a good commit message, not a lesson.
- If "the fix is self-explanatory in the diff" → definitely not a lesson.
