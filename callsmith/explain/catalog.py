"""Markdown catalog for ``callsmith explain <path>``.

Each entry is verbatim markdown. Keys are command-path tuples. The empty tuple
and ``("callsmith",)`` both resolve to the root entry.

Keep bodies self-contained: an agent reading one entry should get enough
context without chaining reads.
"""

from __future__ import annotations

_ROOT = """\
# callsmith

A clonable template for AgentCulture mesh agents. It carries an agent-first CLI
(cited from the teken `python-cli` reference), a mesh identity (`culture.yaml` +
`CLAUDE.md`), the canonical guildmaster skill kit under `.claude/skills/`, and a
buildable/deployable package baseline. Clone it, rename the package, edit
`culture.yaml`, and you have a new agent.

## Verbs

- `callsmith whoami` — identity probe from `culture.yaml`.
- `callsmith learn` — structured self-teaching prompt.
- `callsmith explain <path>` — markdown docs for any noun/verb.
- `callsmith overview` — descriptive snapshot of the agent.
- `callsmith doctor` — check the agent-identity invariants.
- `callsmith cli overview` — describe the CLI surface.

## Exit-code policy

- `0` success
- `1` user-input error
- `2` environment / setup error
- `3+` reserved

## See also

- `callsmith explain whoami`
- `callsmith explain doctor`
"""

_WHOAMI = """\
# callsmith whoami

Reports the agent's identity from `culture.yaml`: nick (`suffix`), backend,
served model, and the package version. Read-only.

## Usage

    callsmith whoami
    callsmith whoami --json
"""

_LEARN = """\
# callsmith learn

Prints a structured self-teaching prompt covering purpose, command map,
exit-code policy, `--json` support, and the `explain` pointer.

## Usage

    callsmith learn
    callsmith learn --json
"""

_EXPLAIN = """\
# callsmith explain <path>

Prints markdown documentation for any noun/verb path. Unlike `--help` (terse,
positional), `explain` is global and addressable by path.

## Usage

    callsmith explain callsmith
    callsmith explain whoami
    callsmith explain --json <path>
"""

_OVERVIEW = """\
# callsmith overview

Read-only descriptive snapshot of the agent: identity (from `culture.yaml`), the
verb surface, and the sibling-pattern artifacts the template carries. Accepts an
ignored `target` so a stray path never hard-fails.

## Usage

    callsmith overview
    callsmith overview --json
"""

_DOCTOR = """\
# callsmith doctor

Checks the agent-identity invariants `steward doctor` verifies:
prompt-file-present and backend-consistency (`colleague` → `AGENTS.colleague.md`), plus a
skills-present check. Exits 1 when unhealthy.

## Usage

    callsmith doctor
    callsmith doctor --json
"""

_CLI = """\
# callsmith cli

Noun group for CLI-surface introspection. `cli overview` describes the CLI
itself (distinct from the global `overview`, which describes the agent).

## Usage

    callsmith cli overview
    callsmith cli overview --json
"""


ENTRIES: dict[tuple[str, ...], str] = {
    (): _ROOT,
    ("callsmith",): _ROOT,
    ("whoami",): _WHOAMI,
    ("learn",): _LEARN,
    ("explain",): _EXPLAIN,
    ("overview",): _OVERVIEW,
    ("doctor",): _DOCTOR,
    ("cli",): _CLI,
    ("cli", "overview"): _CLI,
}
