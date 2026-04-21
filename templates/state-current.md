# Current Thread of Thought

_Last updated: {{DATE}} by Claude Code (palace-init)._ _Update whenever "what we are doing now" materially shifts._

## ☀️ Session start: READ FIRST

**Where we are:** {{ONE_LINE_DESCRIPTION_OF_PROJECT_STATE}}

<!--
  Replace the placeholder above with 2–3 sentences describing the project
  state right now: what branch you're on, what was just shipped or broken,
  and what's queued next. Example:

  > Auth middleware refactor shipped on `feat/auth-v2`, merged to main.
  > SSO integration tested end-to-end against staging IdP. Branch clean.
  > Next: migrate the legacy session-cookie endpoints to JWT, starting
  > with `/api/users/*`.

  Future sessions read this first. Be specific and concrete; avoid generic
  "this project does X" framing — that belongs in README.md.
-->

**What's working right now (demo-ready):**
- {{CAPABILITY_OR_DEMO_1}}
- {{CAPABILITY_OR_DEMO_2}}

**What's NOT live / deferred:**
- {{DEFERRED_ITEM_1}}

## Git state

- **Branch:** {{BRANCH_NAME}}
- **Main:** {{MAIN_STATE}}
- **Latest commits (newest first):**
  - `{{SHA}}` {{COMMIT_SUMMARY}}

## Pending / open loops

1. **{{LOOP_NAME}}** — {{WHAT_IS_BLOCKING_IT_OR_WHAT_IS_NEXT}}

## Invariants worth remembering

<!--
  Non-obvious facts about the codebase that would bite a new contributor.
  Not general "how X works" (that goes in README), but specific gotchas:
    - "Shared secret lives in env var FOO_SHARED_SECRET — changing it in
      one service but not others silently breaks inter-service auth."
    - "Staging DB name does not match prod (suffix `_staging`); migrations
      run with explicit `--env=staging` flag."
    - "Rate limiter keys on X-Forwarded-For; behind a proxy without that
      header, you rate-limit everyone into a single bucket."
-->

- {{INVARIANT_1}}
