# memory-thread

> A file-based thread-of-thought for Claude Code. Your project remembers where it is between sessions, and Claude sees every shift as it happens — including the one about to be wiped by compaction.

## The problem this solves

You finish a 3-hour session with Claude. You come back the next morning — or the context window rolls mid-session — and Claude has no idea where you were. You re-explain the branch, the pending work, the gotchas. Again.

`CLAUDE.md` captures *durable rules*. Plans capture *structured work*. Neither captures the living, shifting **thread of thought** — "where are we right now, what's broken, what did we decide yesterday, what did we learn the hard way".

**memory-thread is that missing memory surface**, backed by two files:

- `.memory-thread/state/current.md` — the thread of thought. Rewritten as work shifts. Committed to git.
- `.memory-thread/lessons/YYYY-MM-DD-*.md` — postmortems for hard-won bugs and non-obvious gotchas. Append-only.

Plus four Claude Code hooks:

| Hook | Event | What it does |
|---|---|---|
| **SessionStart** | Claude opens a new session | Dumps state + last 5 lessons + live git snapshot into context as `<memory-thread>`. New session = already briefed. |
| **UserPromptSubmit** | You send a message | Hashes the state file; when it changes between turns, injects a unified diff as `<memory-thread-drift>`. Also warns when the file hasn't been touched in 7 days. |
| **Stop** | Session ends normally | Nudges Claude to update state/current.md if meaningful work happened. Catches the "forgot to save state before closing" case. |
| **PreCompact** | Claude Code is about to compact the context window | **Urgent nudge** — last chance to save state before conversation detail is lost. The killer feature: compaction becomes an automatic checkpoint. |

Result: the next Claude session knows where you were, what changed, and what came up last time something like this broke.

## Install

```bash
# 1. Clone or add to your Claude Code marketplace
git clone https://github.com/Chappyo7/palace-subconscious
cc plugin install ./palace-subconscious   # (repo will be renamed to memory-thread)

# 2. In your project directory, bootstrap the .memory-thread/ dir
cc
> /thread-init
```

`/thread-init` creates:

```
your-project/
├── .memory-thread/
│   ├── state/current.md       # pre-filled from git log + recent state
│   ├── lessons/.gitkeep       # ready for your first postmortem
│   └── .last_seen/            # gitignored: drift hashes + hook.log
└── .gitignore                 # appended: .memory-thread/.last_seen/
```

From that moment on:

- **Every new Claude Code session in this project** starts with your thread primed (state + lessons + git)
- **Every user prompt** sees a diff of state changes since your last message
- **Every normal session close** nudges Claude to update state
- **Every context compaction** urgently nudges Claude to save state before detail is lost

## Commands

- `/thread-init [description]` — one-time bootstrap per project
- `/remember [topic]` — capture a hard-won insight from the current conversation as `lessons/YYYY-MM-DD-<topic>.md`. Use after solving a non-obvious bug.

## Requirements

- Claude Code CLI ≥ v1.0 (hook support required — SessionStart, UserPromptSubmit, Stop, PreCompact)
- Python ≥ 3.8 — the hook commands try `python3` first, then fall back to `python`. Either works. macOS/Linux already have `python3`; on Windows the official installer from python.org provides both.
- Git — optional but strongly recommended; the session-start prime includes a live `git log` snapshot when a repo is detected.

## What's in the plugin

```
memory-thread/
├── .claude-plugin/plugin.json   # manifest (v0.2.0)
├── hooks/hooks.json             # 4 hooks: SessionStart, UserPromptSubmit, Stop, PreCompact
├── scripts/
│   ├── lib.py                   # pure functions (build_prime_block, check_drift, finalize, git, logging)
│   ├── prime.py                 # SessionStart CLI
│   ├── drift.py                 # UserPromptSubmit CLI
│   └── finalize.py              # Stop + PreCompact CLI (shared, --trigger=<stop|precompact>)
├── commands/
│   ├── thread-init.md           # /thread-init slash command
│   └── remember.md              # /remember slash command
├── skills/
│   └── using-memory-thread/SKILL.md   # teaches Claude the discipline
├── templates/state-current.md   # starter, filled in by /thread-init
├── tests/                       # pytest coverage for lib.py
└── README.md
```

## What you see in a session

**At session start:**

```
<memory-thread>
## state/current.md
# Current Thread of Thought
...your current state file...

## git snapshot (live, at session start)
**branch:** `feat/auth-v2`
**recent commits:**
` ` `
abc1234 feat: wire SSO provider config
def5678 refactor: unify session + jwt middleware
` ` `
**dirty (2 files):**
` ` `
 M src/auth/middleware.ts
?? docs/sso-setup.md
` ` `

## lessons (newest first)
### 2026-04-20-auth-middleware-ordering.md
...lesson content...
</memory-thread>
```

**After state/current.md changes and you send a message:**

```
<memory-thread-drift>
STATE DRIFT since your last turn:
--- state/current.md (last turn)
+++ state/current.md (now)
@@ -7,3 +7,3 @@
-**What's next:** refactor the auth middleware
+**What's next:** ✅ auth refactor shipped on `feat/auth-v2`. Next: wire SSO.
</memory-thread-drift>
```

**When context is about to compact:**

```
<memory-thread-finalize trigger="precompact">
Context is about to compact. This is the LAST CHANCE to capture where
we are into `.memory-thread/state/current.md` before conversation detail
is lost. Update: Where we are · Git state · Pending / open loops · any
new Invariants. Do it NOW, then let the compaction proceed.
</memory-thread-finalize>
```

That's the whole product. Four hooks, two files, two commands, one convention.

## Philosophy

**Thread-as-subconscious.** This isn't a log file, a wiki, or project documentation. It's the *non-articulated background knowledge* your session would otherwise lose when the context window rolls.

Three operational rules:

1. **State decays. Don't append; rewrite.** When a pending item ships, delete it from "Pending". When an invariant is proven, promote it to a lesson. The state file should stay under ~200 lines. Longer = it's drifted into a log.

2. **Lessons are expensive. Write them rarely.** One lesson per postmortem-worthy incident — a bug that took hours, a deploy gotcha, a non-obvious architectural constraint. Not every fix. The signal-to-noise in `lessons/` is the signal-to-noise of future Claude sessions.

3. **Both files are meant to be committed.** This is your team's shared subconscious. Don't write secrets in either. Only `.last_seen/` is per-machine and auto-gitignored.

## FAQ

**Does this bloat my context?** The prime block is capped at ~20 KB (~5k tokens). Drift is a unified diff — typically <1 KB. Finalize nudges are a single sentence. Negligible next to a session's working context.

**What if I don't want every session primed?** Delete `.memory-thread/` from a project and the hooks become no-ops. Or disable the plugin per-project via Claude Code's settings.

**What's in `.last_seen/`?** The drift-detection hash snapshot + a `hook.log` capturing any Python exceptions from the hooks themselves. Both are per-machine and gitignored. If you suspect a hook is silently failing, `cat .memory-thread/.last_seen/hook.log` tells you.

**How is this different from CLAUDE.md?** CLAUDE.md is what's true about the project *always*. memory-thread is what's true *right now*. They complement each other — use both.

**How is this different from MemPalace?** [MemPalace](https://github.com/milla-jovovich/mempalace) is a full AI-memory framework (ChromaDB + semantic search + 29 MCP tools) for verbatim cross-session conversation recall — "what did Claude say about X three weeks ago". memory-thread is a minimalist human-curated snapshot of *where we are now* — "what are we doing and what did we learn the hard way". Different scopes; they coexist.

**How is this different from a plan?** A plan is a pre-written script for multi-step work. State is a snapshot of where you are *mid-flight*. Write plans for upcoming work; use state to remember where you left off executing.

**Does it work with Codex / Gemini CLI / other harnesses?** The scripts are portable Python. The hook wiring is Claude Code-specific (`hooks.json` format + `CLAUDE_PLUGIN_ROOT` / `CLAUDE_PROJECT_DIR` env vars). Other harnesses would need adapters.

## License

MIT (see LICENSE).

## Acknowledgements

The "palace/thread" memory metaphor and the general idea of a Claude Code plugin that primes session context come from **[MemPalace](https://github.com/milla-jovovich/mempalace)** by Milla Jovovich and Ben Sigman — a much more ambitious AI-memory framework (ChromaDB-backed verbatim storage, 29 MCP tools, semantic-search over conversation history, LongMemEval-benchmarked). If you want full cross-session conversational recall, use MemPalace.

memory-thread is a **minimalist complementary take** for a narrower problem: persist *thread-of-thought* (the shifting "what are we doing right now" + hard-won lessons), in two plain-markdown files your whole team can read and commit, with no database, no embeddings, no MCP server. The two tools solve different parts of the same itch and can coexist — MemPalace remembers everything ever said, memory-thread remembers what we decided and what we learned the hard way.

Originally extracted from a multi-service AI project where keeping a week's worth of Claude Code sessions coherent across context-window rolls became a daily pain point. The "state + lessons" split emerged organically: working memory wants to decay, durable lessons want to stay.
