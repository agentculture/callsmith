# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What callsmith is

`callsmith` is the agent and CLI that manages the **lifecycle of invocation
models** — FunctionGemma 270M checkpoints, each finetuned to call *one specific
CLI*. The intended lifecycle: **finetune** a checkpoint for a target CLI,
**publish** it to Hugging Face, **resolve** the right model for a given CLI,
**download** it, and **invoke** — turn arbitrary text into the actual intended
command for that CLI.

**Status: scaffold — the domain is not implemented yet.** What is on disk today
is the `culture-agent-template` baseline, renamed (commit `24621fd`): the
agent-first CLI skeleton, the mesh identity, the vendored skill kit, and the
CI/publish pipeline. There is no finetuning code, no Hugging Face client, no
model resolver, and no invocation path. Nothing in `callsmith/` imports a
third-party package. When you add the domain, add it as new noun groups under
`callsmith/cli/_commands/` following [Adding a noun group](#adding-a-noun-group)
— and keep claims in this file grounded in what is checked in, marking anything
ahead of reality `(planned)`.

Sibling repos in the Organic Development framework:
[`guildmaster`](https://github.com/agentculture/guildmaster) (skills supplier),
[`steward`](https://github.com/agentculture/steward) (alignment — `steward
doctor`, the sibling-pattern baseline), and
[`teken`](https://github.com/agentculture/teken) (the `afi-cli` "Agent First
Interface" scaffolder this CLI is cited from).

## Identity and backend

`culture.yaml` declares one agent:

```yaml
agents:
- suffix: callsmith
  backend: colleague
  model: sakamakismile/Qwen3.6-27B-Text-NVFP4-MTP
```

`backend: colleague` fixes the **resident prompt file** to
`AGENTS.colleague.md` — that is what the mesh runtime reads when it runs
callsmith as a colleague resident (served by a local Qwen model). **This file
(`CLAUDE.md`) is the Claude Code guidance file, not the resident prompt.** To
change how the *resident* behaves, edit `AGENTS.colleague.md`; it currently
holds the generic colleague-resident text inherited from the template and says
nothing about invocation models.

Together the declaration and its prompt file satisfy the two invariants
`steward doctor` verifies — **prompt-file-present** and **backend-consistency**
(`colleague` ↔ `AGENTS.colleague.md`). `callsmith doctor` checks the same two
locally, plus a skills-present check.

`doctor.py`'s `_PROMPT_FILE` holds the whole mapping (`claude` → `CLAUDE.md`,
`colleague` → `AGENTS.colleague.md`, `acp` → `AGENTS.md`, `gemini` →
`GEMINI.md`). Changing `culture.yaml`'s `backend` therefore needs both the
matching prompt file on disk *and* an entry in that map:
`test_doctor_recognizes_declared_backend` asserts `doctor --json` exits `0` with
no "unknown backend" in any check message, so getting either wrong turns the
suite red instead of silently shipping a mis-declared agent.

## Commands

```bash
uv sync                                  # create .venv and install dev deps
uv run pytest -n auto                    # full suite (22 tests, ~1s)
uv run pytest tests/test_cli.py::test_whoami_json -v   # a single test
uv run pytest -k explain -v              # by keyword
uv run teken cli doctor . --strict       # agent-first rubric gate (CI blocks on this)
```

Lint — CI runs each of these; all five must pass:

```bash
uv run black --check callsmith tests     # line length 100
uv run isort --check-only callsmith tests
uv run flake8 callsmith tests
uv run bandit -c pyproject.toml -r callsmith
markdownlint-cli2 "**/*.md" "#node_modules" "#.local" "#.claude/skills" "#.teken"
```

Coverage gate: `fail_under = 60` (`[tool.coverage.report]`). CI publishes
`coverage.xml` to SonarCloud (`agentculture_callsmith`), which blocks the PR on
a red quality gate — but only when `SONAR_TOKEN` is present, so fork PRs and
token-less clones skip it and stay green.

The CLI itself (`uv run callsmith <verb>`, or `python -m callsmith`):

| Verb | What it does |
|------|--------------|
| `whoami` | Nick, version, backend, model — read from `culture.yaml`. |
| `learn` | Structured self-teaching prompt for an agent consumer. |
| `explain <path>` | Markdown docs for any noun/verb path (`explain callsmith` = root). |
| `overview` | Descriptive snapshot of the agent. |
| `doctor` | Agent-identity invariants; exits 1 when unhealthy. |
| `cli overview` | Describes the CLI surface itself (as opposed to the agent). |

## Architecture

The CLI is **cited, not imported**, from teken's `python-cli` reference
(`teken cli cite`) — so `teken` is a dev dependency and the runtime package has
**zero third-party dependencies**. That constraint is load-bearing, not
incidental: `whoami` hand-parses `culture.yaml` line-by-line
(`callsmith/cli/_commands/whoami.py`) rather than importing `yaml`. Adding the
first runtime dependency is a deliberate decision, not a drive-by import — and
when the domain lands (HF hub, transformers, torch), expect it to force one:
put it behind an optional extra if the base CLI can still work without it.

Three contracts hold the surface together, and every one of them is enforced by
a test:

**1. Errors (`callsmith/cli/_errors.py`).** Every failure raises `CliError(code,
message, remediation)`. `main()` → `_dispatch()` catches it, and wraps *any*
other exception into one, so **no Python traceback can reach stderr**. Exit
codes: `0` success, `1` user error, `2` environment error, `3+` reserved.

**2. Streams (`callsmith/cli/_output.py`).** Results to stdout, errors and
diagnostics to stderr, **never mixed** — in text mode *and* JSON mode. Text
errors render as `error: <message>` + `hint: <remediation>`; the `hint:` prefix
is what the rubric greps for.

**3. Argparse routes through the contract too (`callsmith/cli/__init__.py`).**
`_CliArgumentParser` overrides `.error()` so unknown verbs and bad flags emit
the same `error:`/`hint:` shape and exit `1`, not argparse's default exit `2`.
Two subtleties to preserve when you extend the parser:

- Subparsers are built with `parser_class=_CliArgumentParser`, and the `cli`
  noun re-propagates it (`parser_class=type(p)`) to its own sub-level. Forget
  this on a new noun and its parse errors bypass the contract —
  `test_cli_overview_unknown_flag_structured_error` catches exactly that.
- Parse-time errors happen before `args.json` exists, so `main()` pre-scans raw
  argv for `--json` and stashes it on the class-level `_json_hint` before
  `parse_args`.

`callsmith/explain/` is a pure lookup table: `catalog.py` maps command-path
tuples → verbatim markdown, `__init__.py:resolve()` raises `CliError` on a miss.
`()` and `("callsmith",)` both resolve to the root entry.

**Identity resolution is package-relative, not CWD-relative.**
`whoami.find_culture_yaml()` walks up from `__file__`, so `callsmith whoami`
reports *this* agent's identity even when run from inside another repo's
checkout — it never picks up the caller's `culture.yaml`. `doctor` reuses the
same lookup, and both degrade deliberately in a wheel install (no `culture.yaml`
ships beside the package): `whoami` falls back to the literal defaults in
`whoami.py`, and `doctor` reports a single `source_checkout` info check and
exits `0` — there is nothing to diagnose. A new command that needs repo context
must go through `find_culture_yaml()` rather than `Path.cwd()`, or it will
behave differently installed than it does in the source tree.

### Adding a noun group

The end-to-end path, in the order the checks will fail on you:

1. Create `callsmith/cli/_commands/<noun>.py` exporting `register(sub)`. Give
   every parser and sub-parser its own `--json` flag and
   `p.set_defaults(func=...)`. Handlers return `int | None` and raise `CliError`
   on failure.
2. Import it inside `_build_parser()` in `callsmith/cli/__init__.py` and call
   `<noun>.register(sub)` — imports are function-local there, deliberately, to
   keep startup cheap.
3. Add catalog entries in `callsmith/explain/catalog.py` for `("<noun>",)` and
   each `("<noun>", "<verb>")`. `test_every_catalog_path_resolves` iterates
   `known_paths()`, so a stale catalog fails the suite; a *missing* entry fails
   the rubric instead.
4. **Any noun that has action-verbs must also expose `overview`** — the rubric's
   `overview_cli_noun_exists` check. The `cli` noun exists only to satisfy this;
   reuse the shared `render_text` / `emit_overview` helpers in
   `_commands/overview.py`.
5. Descriptive verbs (`overview`, `explain`, `learn`, `doctor`) must never
   hard-fail on a missing target path — `overview` takes an ignored positional
   `target` for exactly this reason.
6. Re-run `uv run teken cli doctor . --strict`. It shells out to the real CLI
   and checks ~20 behaviours (learn ≥200 chars mentioning exit codes/`--json`/
   `explain`, `doctor --json` shape, no traceback on stderr, …).

## Conventions

- **Every PR bumps the version — even docs/config/CI-only PRs.** Use the
  `version-bump` skill (`.claude/skills/version-bump/scripts/bump.py`); it edits
  `pyproject.toml` and prepends a Keep-a-Changelog entry. The `version-check` CI
  job diffs against `origin/main` and blocks merge (and comments on the PR)
  otherwise. `callsmith/__init__.py` reads its version from package metadata, so
  there is only one place to bump.
- **PRs go through the `cicd` skill** (`devex pr` + SonarCloud gating): `status`
  for the quality gate + unresolved threads, `await` to block on both. Sign
  online posts as `- callsmith (Claude)` — `cicd` and `communicate` resolve the
  nick from `culture.yaml` at runtime, so don't hand-write the signature into a
  script.
- **Deploy is automatic.** Pushing to `main` publishes to PyPI via Trusted
  Publishing; non-fork PRs do a TestPyPI dry-run at `<version>.dev<run_number>`.
  Both jobs are path-filtered to `pyproject.toml` and `callsmith/**`, but that
  filter excludes far less than it looks like it does: the every-PR version bump
  edits `pyproject.toml`, so **a docs-only PR does run the TestPyPI dry-run, and
  merging it to `main` does publish that version to PyPI**. The filter only
  spares a commit that touches neither the package nor the version — which
  `version-check` blocks anyway. Assume every merged PR ships a release. The
  pipeline is live, not aspirational: `callsmith 0.6.1` is on PyPI, so the
  `pypi` / `testpypi` environments and the Trusted Publisher are already
  configured.
- **The vendored `.claude/skills/` are cited verbatim** — never reformat or edit
  their scripts, and never `--fix` markdownlint over them (they are excluded in
  `.markdownlint-cli2.yaml` and `sonar-project.properties`). Re-sync from
  guildmaster instead; provenance, the four tracked local divergences, and the
  re-sync recipe live in [`docs/skill-sources.md`](docs/skill-sources.md).
  Prerequisites on PATH: **`devex`** (>=0.21, for `cicd`), **`agtag`** (>=0.1,
  for `communicate`), **`eidetic`** (>=0.10, for `recall`/`remember`), and
  optionally **`colleague`** (only when `ask-colleague` is invoked).
- **Reach for `ask-colleague` reflexively** — it is the teammate at the next
  desk, and its value is a *second, independent mind* (a different
  backend/model), not a stronger one. Before presenting or opening a PR on a
  non-trivial committed diff, run `review`; for a fresh read of an unfamiliar
  area, run `explore`. Both are read-only (throwaway worktree, zero side
  effects), so the reflex is always safe. `write --apply` / `write --pr` is
  side-effecting and needs the user's go-ahead. Colleague's output is a second
  opinion to verify and own, never authority.

### Worktrees

Every worktree you create by hand lives in `../.worktrees.callsmith/<name>/` —
one repo-named directory beside the checkout, one subfolder per worktree:

```bash
git worktree add ../.worktrees.callsmith/<name> -b <branch>
```

Never a shared `../worktrees/`. This workspace holds ~145 sibling projects; a
generic shared folder accumulates orphaned trees from several repos with nothing
indicating ownership, so a stale-tree sweep cannot tell a live lane from junk.
Scope the branch prefix to the work (`resolve/t2`, not `agent/t2`) — plain
`agent/*` collides with leftovers from earlier fan-outs and `git worktree add
-b` fails on an existing branch. Tear down with `git worktree remove <path>`
(`git worktree prune` only clears metadata for directories that are *already*
gone); never `rm -rf` a worktree you did not create.

The vendored `assign-to-workforce` skill's fan-out example uses both the shared
path and `agent/<task-id>` branches. It is cited verbatim and must not be
edited, so **override both** when following it. Tool-managed throwaways are out
of scope: `ask-colleague`'s read-only verbs create a detached worktree under
`${TMPDIR:-/tmp}` and reap it on an EXIT trap, so expect one in `git worktree
list` while such a command is in flight.

### Memory discipline — recall before, remember after

`/recall` before non-trivial work (prior decisions, gotchas, "have we done this
before?"); `/remember` when a non-obvious decision, constraint, or costly gotcha
surfaces — as it happens, not at the end. Don't store what the repo already
records (code structure, git history, this file, `CHANGELOG.md`); store what
you'd otherwise re-derive.

A plain `/remember` lands the record in `<repo-root>/.eidetic/memory` —
**committed and shared** with the team and mesh peers, under scope `callsmith`
(both the Claude and colleague backends resolve the same suffix, so they share
memory). Pass `--visibility private` to keep it in `$HOME/.eidetic/memory`
instead; `/recall` reads both and merges. Note the wrapper's public default is a
deliberate policy override applied in `scripts/remember.sh` — the vendored
`SKILL.md` frontmatter still describes eidetic's upstream *private* default, so
**the script is authoritative, not the description**.

## Layout

```text
callsmith/                agent-first CLI (cited from teken's python-cli reference)
  cli/__init__.py         parser, _CliArgumentParser, _dispatch, exit-code routing
  cli/_errors.py          CliError + exit-code policy
  cli/_output.py          stdout/stderr split (emit_result / emit_error / emit_diagnostic)
  cli/_commands/          one module per verb or noun group, each exporting register()
  explain/catalog.py      markdown catalog keyed by command-path tuple
tests/                    smoke (test_cli.py) + introspection (test_cli_introspection.py)
.claude/skills/           18 vendored skills (cite-don't-import)
docs/skill-sources.md     skill provenance ledger + re-sync procedure
culture.yaml              mesh identity (suffix + backend)
AGENTS.colleague.md       resident prompt read by the mesh runtime
.github/workflows/        tests.yml (test/lint/version-check) + publish.yml (PyPI)
```

## Known drift

Inherited from the template scaffold and **not yet fixed** — verified against
the tree at `0.6.1`:

- The CLI still describes itself as *"a clonable template for AgentCulture mesh
  agents"* in three user-facing places: `_TEXT` and `_as_json_payload()` in
  `cli/_commands/learn.py`, `_ROOT` in `explain/catalog.py`, and the parser
  `description` in `cli/__init__.py`. An agent running `callsmith learn`,
  `callsmith --help`, or `callsmith explain callsmith` is therefore told the
  wrong thing about what this tool does. Three more mentions frame the repo as a
  template without using that exact phrase — `_OVERVIEW` in `explain/catalog.py`
  (also user-facing, via `explain overview`) and the module docstrings of
  `cli/_commands/overview.py` and `cli/_commands/whoami.py`; `git grep -n
  template callsmith/` finds all six. Fixing it is a code change: bump the
  version and update the matching assertions in `tests/`.
- `explain/catalog.py`'s root entry names `CLAUDE.md` as the identity file,
  where the declared `colleague` backend actually uses `AGENTS.colleague.md`
  (the `doctor` entry gets this right).
- `docs/skill-sources.md` ledgers 16 skills but 18 are vendored — `recall` and
  `remember` (from `eidetic-cli`, via rollout-cli's `eidetic-memory` recipe) have
  no row. Add them when you next touch that file.
