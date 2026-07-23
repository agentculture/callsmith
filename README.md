# callsmith

Agent and CLI that manages the lifecycle of **invocation models**: FunctionGemma
270M checkpoints, each finetuned to call one specific CLI. Finetunes them,
publishes to Hugging Face, resolves the right model for a target CLI, downloads
it, and turns any text into the actual intended command.

## Status

**Scaffold.** callsmith was scaffolded from `culture-agent-template` and
currently ships only the agent baseline — the agent-first CLI skeleton, the mesh
identity, the vendored skill kit, and the CI/publish pipeline. The lifecycle
above is the target, not yet the implementation: there is no finetuning code, no
Hugging Face client, no model resolver, and no invocation path on disk today.

What works right now is the introspection surface below.

## What's here

- **An agent-first CLI** cited from [teken](https://github.com/agentculture/teken)
  (`afi-cli`) — the runtime package has **no third-party dependencies**.
- **A mesh identity** — `culture.yaml` (`suffix: callsmith`, `backend:
  colleague`) and the matching resident prompt file `AGENTS.colleague.md`.
- **18 vendored skills** under `.claude/skills/`, cited (not imported) from
  guildmaster, devague, colleague, and eidetic-cli. Provenance and the re-sync
  procedure: [`docs/skill-sources.md`](docs/skill-sources.md).
- **A build + deploy baseline** — pytest, five lint gates, the agent-first
  rubric gate, SonarCloud, and PyPI Trusted Publishing wired into GitHub Actions.

## Install

Requires Python 3.12+; nothing else.

```bash
uv tool install callsmith    # or: pipx install callsmith
callsmith --version
callsmith explain callsmith  # markdown docs for any noun/verb path
callsmith learn --json       # self-teaching prompt, structured
```

No `culture.yaml` ships inside the wheel, so an installed callsmith has no
agent identity to report: `whoami` prints its literal fallbacks (`backend` and
`model` are `unknown`) and `doctor` reports a single `source_checkout` info
check and exits `0`. Both report real identity from a source checkout — see
Develop below.

## Develop

```bash
uv sync                                 # .venv + dev deps
uv run pytest -n auto                   # full suite (22 tests, ~1s)
uv run callsmith explain callsmith      # docs for any noun/verb path
uv run callsmith doctor                 # agent-identity invariants; exits 1 when unhealthy
uv run teken cli doctor . --strict      # the agent-first rubric gate CI runs
```

Lint (CI runs all five): `black --check`, `isort --check-only`, `flake8`,
`bandit -c pyproject.toml -r callsmith`, and `markdownlint-cli2`.

## CLI

| Verb | What it does |
|------|--------------|
| `whoami` | Report this agent's nick, version, backend, and model from `culture.yaml`. |
| `learn` | Print a structured self-teaching prompt. |
| `explain <path>` | Markdown docs for any noun/verb path. |
| `overview` | Read-only descriptive snapshot of the agent. |
| `doctor` | Check the agent-identity invariants (prompt-file-present, backend-consistency). |
| `cli overview` | Describe the CLI surface itself. |

Every command supports `--json`. Results go to stdout, errors/diagnostics to
stderr (never mixed). Exit codes: `0` success, `1` user error, `2` environment
error, `3+` reserved.

## Contributing

Every PR bumps the version — even docs-only ones; the `version-check` CI job
blocks merge otherwise. See [`CLAUDE.md`](CLAUDE.md) for the full conventions:
the CLI's error/output contracts, how to add a noun group, the `cicd` PR lane,
worktree layout, and deploy setup.

## License

Apache 2.0 — see [`LICENSE`](LICENSE).
