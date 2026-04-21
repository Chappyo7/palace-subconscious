# palace-subconscious

> A file-based "subconscious" for Claude Code. Your project remembers what it's doing between sessions, and Claude sees every change as it happens.

## The problem this solves

You finish a 3-hour coding session with Claude. You come back the next morning — or the compactor kicks in mid-session — and Claude has no idea what you were working on. You re-explain the branch, the pending work, the gotchas. Again.

CLAUDE.md captures durable rules. Plans capture structured work. Neither captures the living, shifting *thread of thought* — "where are we right now, what's broken, what did we decide yesterday".

**palace-subconscious is that missing memory surface**, backed by two files in your repo:

- `.palace-context/state/current.md` — the thread of thought. Rewritten as work shifts. Committed to git.
- `.palace-context/lessons/YYYY-MM-DD-*.md` — postmortems for hard-won bugs and non-obvious gotchas. Append-only.

Plus two Claude Code hooks:

- **SessionStart** — reads state + last 5 lessons, injects as `<palace-context>` at the top of every new session so Claude picks up cold.
- **UserPromptSubmit** — hashes state between turns, emits a `<palace-drift>` unified diff when it changes so Claude sees *what moved* since your last message.

Result: the next Claude session knows where you were, what changed, and what came up last time something like this broke.

## Install

```bash
# 1. Clone or add to your Claude Code marketplace
git clone https://github.com/spectre-gaming/palace-subconscious
cc plugin install ./palace-subconscious

# 2. In your project directory, bootstrap the .palace-context/ dir
cc
> /palace-init
```

`/palace-init` creates:

```
your-project/
├── .palace-context/
│   ├── state/current.md       # pre-filled from git log + recent state
│   ├── lessons/.gitkeep       # ready for your first postmortem
│   └── .last_seen/            # added to .gitignore automatically
└── .gitignore                 # appended: .palace-context/.last_seen/
```

From that moment on, **every new Claude Code session in this project** starts with your palace state primed, and **every user prompt** sees a diff of state changes.

## Requirements

- Claude Code CLI ≥ v1.0 (hook support required)
- Python ≥ 3.8 — the hook commands try `python3` first, then fall back to `python`, so either will work. On macOS/Linux `python3` is standard; on Windows the official installer from python.org provides both.

## What's in the plugin

```
palace-subconscious/
├── .claude-plugin/plugin.json   # manifest
├── hooks/hooks.json             # SessionStart + UserPromptSubmit wiring
├── scripts/
│   ├── lib.py                   # pure functions (build_prime_block, check_drift)
│   ├── prime.py                 # SessionStart hook CLI
│   └── drift.py                 # UserPromptSubmit hook CLI
├── skills/
│   ├── palace-init/SKILL.md                 # /palace-init bootstrap command
│   └── using-palace-subconscious/SKILL.md   # teaches Claude the conventions
└── templates/state-current.md   # starter template filled in by /palace-init
```

## Philosophy

**Palace-as-subconscious.** The word matters. This isn't a log file, it isn't a wiki, it isn't project documentation. It's the *non-articulated background knowledge* your session would otherwise lose when the context window rolls.

Three operational rules that come from that framing:

1. **State decays. Don't append; rewrite.** When a pending item ships, delete it from "Pending". When an invariant is proven, promote it to a lesson. The state file should stay under ~200 lines. If it's longer, it's drifted into a log.

2. **Lessons are expensive. Write them rarely.** One lesson per postmortem-worthy incident — a bug that took hours, a deploy gotcha, a non-obvious architectural constraint. Not every fix. The signal-to-noise in `lessons/` is the signal-to-noise of future Claude sessions.

3. **Both files are meant to be committed.** This is your team's shared subconscious. Don't write secrets in either. The `.last_seen/` snapshot is the only per-machine artifact and it's auto-gitignored.

## What you see in a session

**At session start:**

```
<palace-context>
## state/current.md
# Current Thread of Thought

...your current state file...

## lessons (newest first)
### 2026-04-20-claude-code-hook-matcher-field.md
...lesson content...
</palace-context>
```

**After you edit state/current.md (or Claude does) and send a new message:**

```
<palace-drift>
STATE DRIFT since your last turn:
--- state/current.md (last turn)
+++ state/current.md (now)
@@ -7,3 +7,3 @@
-**What's next:** refactor the auth middleware
+**What's next:** ✅ auth refactor shipped on `feat/auth-v2`. Next: wire SSO.
</palace-drift>
```

That's the whole product. Two hooks, two files, one convention.

## Frequently asked

**Does this bloat my context?** The prime block is capped at ~20 KB (~5k tokens). Drift is just a unified diff of the change — typically <1 KB. Both are small compared to a session's working context.

**What if I don't want every session primed?** Delete `.palace-context/` from a project and the hooks become no-ops. Or disable the plugin per-project via Claude Code's settings.

**How is this different from CLAUDE.md?** CLAUDE.md is what's true about the project always. palace-subconscious is what's true right now. They complement each other — use both.

**How is this different from a plan?** A plan is a pre-written script for multi-step work. State is a snapshot of where you are *mid-flight*. You write plans for upcoming work and use state to remember where you left off executing.

**Does it work with Codex / Gemini CLI / other harnesses?** The scripts are portable Python. The hook wiring is Claude Code-specific (`hooks.json` format). Other harnesses would need adapters.

## License

MIT (see LICENSE).

## Acknowledgements

The "palace" memory metaphor and the general idea of a Claude Code plugin that primes session context come from **[MemPalace](https://github.com/milla-jovovich/mempalace)** by Milla Jovovich and Ben Sigman — a much more ambitious AI-memory framework (ChromaDB-backed verbatim storage, 29 MCP tools, semantic-search over conversation history, LongMemEval-benchmarked). If you want full cross-session conversational recall, use MemPalace.

palace-subconscious is a **minimalist complementary take** for a narrower problem: persist *thread-of-thought* (the shifting "what are we doing right now" + hard-won lessons), in two plain-markdown files your whole team can read and commit, with no database, no embeddings, no MCP server. The two tools solve different parts of the same itch and can coexist — MemPalace remembers everything ever said, palace-subconscious remembers what we decided and what we learned the hard way.

Originally extracted from a multi-service AI project where keeping a week's worth of Claude Code sessions coherent across context-window rolls became a daily pain point. The "state + lessons" split emerged organically: working memory wants to decay, durable lessons want to stay.
