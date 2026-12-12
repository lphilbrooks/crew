---
name: crew
description: >-
  Split work across coding agents from other vendors: break a request into pieces (code review,
  second opinions, implementation, web research, summarising) and send them, several at once if
  they're independent, to OpenAI Codex (`codex`), Anthropic Claude Code (`claude`), Google
  Antigravity (`agy`), OpenCode (`opencode`, any provider it supports) or a model API directly
  (`api`: OpenRouter, DeepSeek, Groq, Ollama and other OpenAI-compatible providers), then check and
  combine the results. Works from any of them, so Claude can ask Codex for a review and Codex can
  ask Claude. Each task gets its own permission scope (file access, web,
  network) and every run is recorded on disk. Use only when the user explicitly asks to involve
  another agent, e.g. "/crew", "have codex review this", "get claude's opinion on this", "ask
  gemini to look this up", "delegate this to codex".
license: MIT (see LICENSE)
compatibility: >-
  Requires Python 3.9+ and git, plus at least one of the codex, claude, agy or opencode CLIs
  installed and signed in, or an API key for a provider such as OpenRouter, with network access. Runs on Windows, macOS and Linux. Callable from Claude Code,
  Codex or any agent that loads SKILL.md skills and can run shell commands.
metadata:
  version: "1.10.0"
---

# crew

crew lets you act as a team lead. Split the user's request into pieces where that helps, send each
piece to an agent from another vendor with a permission scope you choose (independent pieces in
parallel), then check the answers, follow up where needed, and combine the results. Each
`crew.py run` is one piece. You keep ownership of the plan, the judgment and every commit. Only
use crew when the user asks for it.

The script is `scripts/crew.py` in this skill's folder (Python 3.9+). Run it with `python3`, or
`python` on Windows. Below, `crew.py` means its full path. If a `crew` command is on PATH, use it
instead: it runs the same script and is easier to let out of a sandbox.

## Before the first task

1. Always pass `--caller` with your own name (`codex`, `claude` or `agy`). crew then skips your
   model family, so the user gets a second opinion from a different one. From OpenCode, pass your
   model too, e.g. `--caller opencode:openrouter/anthropic/claude-sonnet-5-5`, since OpenCode can
   run any family.
2. Each `run` prints the agent it chose, and `--wait` prints a `WARNING agent choice` line when
   that agent is from your own model family. `review` and `check` refuse to run on your own family
   unless you name the agent with `--agent`. If a run fails because nothing suitable is installed,
   run `crew.py doctor` and show the user the output. `crew.py roles --caller <you>` shows every
   role at once. Don't change the user's config unless they ask.
3. crew must run outside your own sandbox (Codex's, or Claude Code's when it is on): it writes to
   `~/.crew` and starts agents that need the network and the user's logins. Inside one it can't see
   those logins or the models each CLI offers, so a missing login, "0 models" or "not installed"
   from a sandboxed run says nothing about the real setup; `doctor` and `models` say when they are
   sandboxed. Claude Code: run it with the sandbox off (or as `crew` if `sandbox.excludedCommands`
   lists it). Codex: ask the user to approve running it unsandboxed.

## Running a task

Every task is one command: a role says what kind of job it is, and `--agent` says which model
does it. Leave `--agent` out to use the role's default.

```sh
crew.py run --caller <you> --role <role> [--agent <model>[@effort]] --cd <repo> --task "<what to do>" --wait
crew.py run --caller <you> --role <role> --cd <repo> --task-file <file> --wait   # longer tasks
```

### Research, review, build

| Job | Command | Default model | Notes |
|---|---|---|---|
| Research | `--role research` | `hydrogen@medium` (Gemini 4 Hydrogen, Google Search built in; falls back to `neon`) | read + web. Run `crew.py setup-agy-web` once so agy can open pages, not only search |
| Review | `--role review` | `sol@high` (Codex), then Opus, then `carbon` | verify: can run tests (Carbon via agy can't, so it reviews read-only). `--target uncommitted` (default), `commit:<sha>` or `base:<branch>` |
| Build | `--role build` | `sol@medium` (Codex) | write; never commits. agy can edit files but not run commands, so give it work you will test yourself |

Other roles: `check` (second opinion on a plan or claim, can run tests), `build-light` (boilerplate,
fixtures), `light` (summaries, drafts, read-only). `build` is the same role as `implement`, and
`build-light` as `implement-light`. The user may have changed the defaults: `crew.py roles` shows
the real setup.

### Naming a model

When the user names a model ("use gemini carbon, medium effort"), pass it with `--agent`:
`--agent carbon@medium`, or `--agent "gemini carbon" --effort medium`. Plain names work too
(`gemini` or `flash` for Hydrogen, `codex`, `opus via agy`). A named model is always used, even from your own vendor.

Family names (`sol`, `astra`, `opus`, `fable`, `carbon`, ...) always mean the newest version, so
you never need to look a model up: `crew.py roles` and each run print the exact model. When the user
names an exact version, pass the id as it is (`--agent gpt-6.2-sol`, `gpt-6.2-sol@low`,
`gemini-4-neon-high`, `claude-fable-5-1`); crew knows which CLI runs it.

| Name | CLI | Efforts (default first) | Good for |
|---|---|---|---|
| `hydrogen` | agy | medium, low, high, xhigh | newest Gemini Hydrogen (now 4; succeeded Flash): fast research with Google Search, light builds |
| `neon` | agy | high, low, medium, xhigh | newest Gemini Neon (now 4), between Hydrogen and Carbon: coding, reasoning, reviews; paid Pro and Ultra |
| `carbon` | agy | high, low, medium | newest Gemini Carbon (now 4), Google's strongest: hardest reasoning and reviews; in agy on Google AI Ultra and Enterprise plans |
| `carbon-api` | api | high, low, medium | Gemini 4 Carbon through the Gemini API (paid `GEMINI_API_KEY`), read-only, no tools |
| `agy-opus`, `agy-sonnet` | agy | high, low, medium | newest Claude Opus or Sonnet through agy: saves the Claude plan, but it is still Claude |
| `sol` | codex | high, low, medium, xhigh, max, ultra | newest Sol (now GPT-6.2): reviews and harder builds |
| `astra` | codex | high, low, medium, xhigh, max, ultra, persistent | newest Astra (now GPT-6.3), OpenAI's most capable: frontier reasoning, slower and dearer |
| `sol-6.1`, `astra-6.2`, `astra-6` | codex | high, low, medium, xhigh, max, ultra | previous Sol and Astra models |
| `terra` | codex | medium, low, high, xhigh, max, ultra | newest Terra (now GPT-6.1), the mid tier: about 3x faster than Sol; light builds |
| `luna` | codex | medium, low, high, xhigh, max | newest Luna (now GPT-6): fastest, cheapest; lookups and summaries |
| `sol-6` | codex | high, low, medium, xhigh, max, ultra | GPT-6 Sol, older |
| `sol-5.6` | codex | high, low, medium, xhigh, max, ultra | GPT-5.6 Sol, older; retires 23 Dec 2026 |
| `terra-5.6` | codex | medium, low, high, xhigh, max, ultra | GPT-5.6 Terra, older; retires 23 Dec 2026 |
| `luna-5.6` | codex | medium, low, high, xhigh, max | GPT-5.6 Luna, older |
| `opus`, `sonnet`, `fable`, `fable-5.1` | claude | high, low, medium, xhigh, max | newest Claude Opus, Sonnet and Fable (now 5.5, 5.5 and 5.2); `fable-5.1` the previous Fable |
| `haiku` | claude | medium, low, high, xhigh, max | newest Claude Haiku: cheap research and summaries |

`ultra` lets Codex hand parts of the task to its own sub-agents, and `persistent` (6.3 Astra only)
is slower still: both are costly, so use them only when the user asks. An effort the model doesn't take is refused with the list it does take. Any other model id works
as `backend:model[@effort]`, e.g. `agy:gemini-4-hydrogen-high`. `crew.py models` prints this
list, other names it understands, and which models the installed CLIs offer or lack.

How crew keeps this current, without slowing a run: family names follow the newest version in
each CLI's own model list (codex's cache; `agy models`), with models.dev as the fallback where a
CLI has no list (always for Claude). The lists are cached; once a day a background process
refreshes them, so a run only reads files. Codex names only move on once crew has seen that the
codex CLI is new enough to run them. A role skips a model its CLI has dropped, and a model codex
marks as retiring runs as its named successor; the run's note says so. Only a brand-new family
needs a catalogue entry, and its exact id works meanwhile.

### Choose the scope every time

Give each task the least it needs. Flags override the role's defaults for one call.

- `--access read`: may not change any file.
- `--access verify`: may build and run tests, and write only to its scratch folder
  (`$CREW_SCRATCH`). Any change to the repository is reported as a violation.
- `--access write`: may edit files. Every changed file is listed.
- `--web` or `--no-web`: web search and page reading.
- `--network` or `--no-network`: network for the agent's commands, e.g. installing test
  dependencies (Codex and Claude only).

crew prints how each limit is enforced, and refuses scopes a backend can't honour (agy can't
`verify`; `api` agents can't `write` or use the web).
- Codex's sandbox is a hard limit.
- Claude's tool list is a hard limit, and so is its sandbox on macOS and Linux.
- OpenCode's permission rules are a hard limit on its tools, but its shell has no sandbox: in
  `verify`, repository writes and network are instructions plus a git check.
- `api` agents have no tools at all: they see only the task text, so put everything they need in
  it (reviews embed the diff automatically).
- agy's file limits, and Claude's shell on native Windows, are instructions plus a git check.

See [references/permissions.md](references/permissions.md).

Other options:

| Option | Does |
|---|---|
| `--agent <model>` | a model name from the table above, an alias, or `backend[+provider]:model[@effort]`, e.g. `codex:gpt-6.2-sol@high`, `opencode:openrouter/<model>`, `api:openrouter/<model>` or `claude+openrouter:<model>` (always honoured) |
| `--effort` | override the reasoning effort |
| `--model` | override only the model id, keeping the role's CLI |
| `--view hidden\|tab` | hidden, or in a terminal tab |
| `--no-hold` | close the tab when the task finishes |
| `--slug` | name the run folder |
| `--max-minutes` | kill the agent after this long |
| `--panel [N]` | send the task to N agents (default 2) from different model families at once |
| `--brief` | with `--wait` or `collect`, print only the first 40 lines of the answer and its path |
| `--worktree` | run in a new git worktree from HEAD; kept with its branch if the agent changed files. Use it for parallel `write` tasks |
| `--stall-minutes`, `--max-cost` | stop a silent agent; cap (Claude) or flag (others) the cost of a run |

**Panels.** For research where being wrong is costly, `--panel` asks agents from two model
families the same question. Their mistakes rarely overlap, so read where they disagree and check
those claims yourself before using them. `crew.py collect <panel folder>` reprints all answers.

**Usage limits.** crew skips a vendor that is at its usage limit, and if an agent hits its limit
during a task, the task moves on to the next agent in the role automatically (`--wait` follows
it). An agent you named with `--agent` is never swapped. `crew.py quota` shows each vendor's
last known usage.

### Waiting for results

Quick lookups can run in the foreground with `--wait`. Reviews and implementation usually take
2 to 15 minutes, and so does bigger research. Run those in a background shell if you have one and
keep working. If your shell limits how long a command may run, start the task without `--wait`
and call `crew.py collect <run folder> --timeout <seconds>` with a timeout below that limit,
repeating until it finishes. The task keeps running between calls.

`crew.py stop <run folder or panel folder>` stops a task that has gone wrong. It is recorded as
`cancelled`, and any files it changed are left for you to inspect.

Use `--brief` when several answers will come back, or an answer may be long: it prints the first
40 lines and the path to `final.md`, so you can read the rest only where you need it.

Independent tasks can run in parallel. Parallel `write` tasks in one repository must touch
different files, and each task must say which, unless each runs with `--worktree`. A kept worktree
holds the change on branch `crew/<run>`: review it there, then bring it into the user's checkout.
A `read` or `verify` task that runs alongside a `write` task in the same repository doesn't count
that task's changes as violations once it has finished; if it is still running, collect the read
task again after it finishes.

`--wait` prints the status, the scope, any violations or changed files, and the agent's answer.
After a task with web access, it also lists any cited URL that failed and any package version
the registries don't confirm: check those before relying on the answer.
If the model that ran differs from the one asked for, it says so (`ran <model>`): Claude Code
resolves short names itself and can lag a release. Research defaults to `medium` effort; pass
`--effort high` for knowledge-heavy research.
It exits 0 for ok, 2 for any other status, 3 if the wait timed out and 1 for usage errors.

## Statuses

| Status | Means |
|---|---|
| `ok` | finished with an answer |
| `empty` | finished with no answer |
| `agent-error` | the agent failed; `note` has its error |
| `permission-denied` | it needed something outside its scope; see `denied_tools` |
| `scope-violation` | repository files changed that the access level forbids; your own edits during the run count too |
| `timeout` | killed at `--max-minutes` |
| `harness-error` | crew's runner failed or was closed |
| `limited` | the vendor's usage limit was hit; `note` says whether it was sent on to another agent |
| `cancelled` | stopped with `crew.py stop` |
| `stalled` | killed after printing nothing for `--stall-minutes` |

## Follow-ups

For Codex, Claude, OpenCode and `api` agents,
`crew.py run --resume <run folder> --task "<what to change>" --wait` continues the same session
with the same scope.

## Writing tasks and checking results

- The agent hasn't seen this conversation. Read
  [references/writing-tasks.md](references/writing-tasks.md) before your first task in a session.
- Check every result before acting on it:
  [references/checking-results.md](references/checking-results.md). Confirm review findings in the
  code, run the project's checks yourself after `implement`, and read the diff.
- Don't reset, checkout, stash or clean the working tree before you've looked at an
  implementation. It's the only copy of the work.
- Tell the user which findings you accepted and which you rejected, and why.

## Privacy

The task, and any files the agent reads, go to that vendor under the user's plan and its data
terms. With OpenRouter (or OpenCode set up with it) the task also goes to whichever company hosts
the model. Check the user is happy with that before sending private material. Never put secrets in a
task, because run folders under `~/.crew/runs/` keep a copy. When a review pastes the diff into
the prompt, untracked files whose names suggest secrets (`.env`, keys, credentials) and files over
100 KB are left out by name only.
