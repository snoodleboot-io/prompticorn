# CLI Command Reference

## Overview

The `prompticorn` CLI builds AI coding-assistant configurations from a shared
prompt library. It discovers a registry of agents (and their subagents) bundled
with the package, asks you about your project, and generates tool-specific
configuration files for the assistant you choose.

| Command | Purpose |
|---------|---------|
| `prompticorn init` | Interactive setup: ask questions, save config, generate tool files |
| `prompticorn list` | List all discovered agents, subagents, and prompt variants |
| `prompticorn validate` | Validate the bundled agents/ registry structure |
| `prompticorn switch` | Switch the active AI assistant and regenerate configs |
| `prompticorn swap` | Change active personas and regenerate configs |
| `prompticorn update` | Edit individual config options interactively |
| `prompticorn build` | Rebuild the selected tool's configuration and check it against the lock |
| `prompticorn lock` | Record what this project resolved to, in `.prompticorn/prompticorn.lock` |
| `prompticorn verify` | Check that generated output still matches the lock. Writes nothing |
| `prompticorn regenerate` | Throw the generated tree away and rebuild it from the lock |
| `prompticorn upgrade` | Re-resolve, show the diff, then apply tree and lock atomically |
| `prompticorn rollback` | Return to the previous lock and the tree it describes |

The last four are the source/generated wall: generated directories are
disposable, and these are the commands that make that safe to rely on. See
[GENERATED_OUTPUT.md](./GENERATED_OUTPUT.md).

### Supported AI assistants

`prompticorn` generates configuration for five AI tools (Kilo is offered in two
flavors — CLI and IDE):

| Tool | Selection label | Output |
|------|-----------------|--------|
| Kilo Code (CLI) | `Kilo CLI` (`kilo-cli`) | `.opencode/rules/` with collapsed mode files |
| Kilo Code (IDE) | `Kilo IDE` (`kilo-ide`) | `.kilo/agents/` individual agent files |
| Claude | `Claude` (`claude`) | `.claude/` directory with Markdown agent files and `CLAUDE.md` |
| Cline | `Cline` (`cline`) | `.clinerules` file (concatenated rules) |
| Cursor | `Cursor` (`cursor`) | `.cursor/rules/` directory + `.cursorrules` |
| GitHub Copilot | `Copilot` (`copilot`) | `.github/copilot-instructions.md` |

### Version

The package version is dynamic. `pyproject.toml` declares
`dynamic = ["version"]`, sourced from `prompticorn/__about__.py`, and the real
version (`MAJOR.MINOR.PATCH`) is injected by CI/CD at build time. Local and
editable installs report the development placeholder `0.0.0.dev0`. There is no
hard-coded release number.

## Global Options

- `--help`: Show a help message and exit. Works on the root command and on every
  subcommand (for example, `prompticorn init --help`).

---

## `prompticorn init`

Interactively initialize the prompt configuration for your project. This is the
main setup command. It walks through a series of questions, writes the
configuration to `.prompticorn/.prompticorn.yaml`, and generates the selected
tool's configuration files.

**Usage:**
```bash
prompticorn init
```

`init` is fully interactive — there are no flags or arguments. Navigate with the
up/down arrows (or number keys) and press Enter to accept a default.

### Interactive flow

1. **Which AI assistant would you like to configure?**
   Choose one of: `Kilo CLI`, `Kilo IDE`, `Claude`, `Cline`, `Cursor`,
   `Copilot`. The default selection is `Kilo IDE`.

2. **What type of repository is this?**
   Choose `single-language` or `multi-language-monorepo`.

3. **Which prompt variant would you like to use?**
   - `Minimal` — lightweight prompts for faster tokens and lower cost (default).
   - `Verbose` — detailed prompts with more examples and explanations.

4. **Which personas will be working on this codebase?**
   Multi-select. Only agents and workflows for the selected personas are
   generated (a few universal agents are always included — see
   [`prompticorn swap`](#prompticorn-swap)). Use Space to toggle and Enter to
   confirm.

5. **Language questions.**
   - For `single-language`: pick your primary language, then answer
     language-specific questions (runtime version, package manager, test
     framework, linter, formatter, coverage targets, abstract-class style, etc.).
   - For `multi-language-monorepo`: add folders one at a time (`backend`/
     `frontend` presets or a custom path), pick a language per folder, and answer
     that folder's language questions inline. Missing folders are created on disk.

6. **Project questions** (asked once, language-agnostic). These populate the
   project-level fields of the core conventions. Each has a "Not specified"
   option that renders as a clear placeholder in the conventions.

   | Question | Options |
   |----------|---------|
   | Source-tree layout | `flat` (default), `src` |
   | Database | Not specified, PostgreSQL, MySQL, SQLite, MongoDB, DynamoDB, Redis |
   | ORM / query layer | Not specified, SQLAlchemy, Prisma, Django ORM, GORM, TypeORM, Raw SQL |
   | Error-handling pattern | Not specified, Exceptions, Result type, Error values / codes |
   | Commit message style | Not specified, Conventional Commits, Free-form |
   | Soft PR size limit (lines) | Not specified, 200, 400, 800 |
   | Deployment target | Not specified, AWS Lambda, AWS ECS, Kubernetes, GKE, Vercel, Heroku, On-prem |

   The layout choice is stored as `project.layout_style`. `flat` keeps your
   package/modules at the repo root (the idiomatic default); `src` nests sources
   under a `src/` directory. The per-language standard source tree is rendered
   into the generated core conventions.

7. **Save & generate.** The configuration is written to
   `.prompticorn/.prompticorn.yaml`. If you are switching away from a previously
   configured tool, that tool's old artifacts are removed first. Finally, the
   selected tool's configuration files are generated.

### Example output

```
============================================================
  Configuration saved!
============================================================

  Config file: .prompticorn/.prompticorn.yaml

------------------------------------------------------------
  Generating AI assistant configurations (minimal)...
------------------------------------------------------------
  Created .kilo/agents/code.md
  Created .kilo/agents/test.md
  Created .kilo/agents/review.md
  Created .kilo/agents/refactor.md
  ... (only agents for selected personas, plus universal agents)

============================================================
  Setup complete!
============================================================
```

> The generated configs are populated with your actual spec choices (language,
> runtime, package manager, test framework, linter, formatter, coverage targets,
> abstract-class style) and project settings, woven into the core conventions.

---

## `prompticorn list`

List every agent discovered in the bundled agents registry, together with each
agent's subagents and their `minimal`/`verbose` prompt variants. This command is
discovery-based: it inspects the bundled `prompticorn/agents/` directory through
the agent registry. It does **not** read your generated config or any
`prompts/` directory.

For each agent the base `prompt.md` is shown. For each subagent the available
`minimal/prompt.md` and `verbose/prompt.md` variants are shown. Files present on
disk are marked `✓`; absent files are marked `✗ MISSING`.

**Usage:**
```bash
prompticorn list
```

**Example output:**
```
AGENT REGISTRY

architect  — System design, architecture planning, and technical decisions
  ✓  prompt.md
  subagents:
    architect-data-model
      ✓  minimal/prompt.md
      ✓  verbose/prompt.md
    architect-scaffold
      ✓  minimal/prompt.md
      ✓  verbose/prompt.md

code  — Implement features and make direct code changes
  ✓  prompt.md
  subagents:
    code-implementation
      ✓  minimal/prompt.md
      ✓  verbose/prompt.md

test  — Write comprehensive tests with a coverage-first approach
  ✓  prompt.md
  ...
```

If the registry cannot be loaded, the command prints
`✗ Failed to load agent registry: <reason>` and exits with status `1`.

---

## `prompticorn validate`

Validate the structure of the bundled agents registry and confirm that every
discovered agent loads cleanly. Like `list`, this command is discovery-based and
checks the `agents/` structure — it does **not** validate a flat `prompts/`
layout or your generated output files.

**Checks performed:**
- Each agent has a base `prompt.md` (or its `minimal`/`verbose` variants).
- Each subagent has `minimal/` and `verbose/` variant directories, each with a
  `prompt.md`.
- All discovered agents parse without load errors.

**Usage:**
```bash
prompticorn validate
```

**Example output (success):**
```
▶ Validating agent registry...

  ✓ Registry valid: 25 agents, 82 subagents.
```

**Example output (failure):**
```
▶ Validating agent registry...

  ✗ agents/code/subagents/code-implementation/verbose/prompt.md: missing
  ✗ load error: <details>

  2 issue(s) found.
```

On success the command reports the number of top-level agents and subagents and
exits `0`. On failure it lists each structural issue and exits `1`.

---

## `prompticorn switch`

Switch to a different AI assistant tool. The existing
`.prompticorn/.prompticorn.yaml` configuration is reused; only the output format
and location change. Old artifacts from the previous tool are removed before the
new tool's configuration is generated, and the selected tool is saved back to the
config (`ai_tool`).

**Usage:**
```bash
prompticorn switch [TOOL_NAME]
```

**Argument:**
- `TOOL_NAME` (optional): one of `kilo-cli`, `kilo-ide`, `claude`, `cline`,
  `cursor`, `copilot`. The name is normalized (case and separators are
  ignored, e.g. `Kilo-IDE` → `kilo-ide`). If omitted, an interactive menu is
  shown.

A configuration must already exist; if not, the command prints an error telling
you to run `prompticorn init` first.

**Examples:**
```bash
prompticorn switch              # interactive menu
prompticorn switch kilo-ide     # switch directly to Kilo IDE
prompticorn switch claude       # switch directly to Claude
prompticorn switch cline        # switch directly to Cline
```

**Example output:**
```
============================================================
  Switching AI Tool
============================================================

  Current tool: kilo-ide
  Target tool:   claude

------------------------------------------------------------
  Removing old artifacts...
    Removed directory: .kilo

------------------------------------------------------------
  Generating claude configuration...
    Created CLAUDE.md
    Created .claude/agents/code.md
    ...

============================================================
  Switched to claude!
============================================================
```

---

## `prompticorn swap`

Change which personas (roles) are active and regenerate the configuration with
only the agents relevant to the selected personas. The currently configured tool
and its existing artifacts are reused — `swap` removes the current tool's
generated artifacts and rebuilds them with the new persona filter.

A configuration and a configured AI tool must already exist; otherwise the
command tells you to run `prompticorn init` first.

Universal agents — `ask`, `debug`, `explain`, `plan`, and `orchestrator` — are
always generated regardless of persona selection.

**Usage:**
```bash
prompticorn swap
```

`swap` is interactive only. The persona menu is pre-checked with your current
selection; if you confirm without changing anything, the command reports
"No changes made" and exits without regenerating.

**Example output:**
```
============================================================
  Swap Personas
============================================================

  Current personas: Software Engineer (Fullstack)

------------------------------------------------------------
  Persona Changes
------------------------------------------------------------
  Added: DevOps Engineer

------------------------------------------------------------
  Removing old artifacts...
    Removed directory: .kilo

------------------------------------------------------------
  Regenerating kilo-ide configuration...
    Created .kilo/agents/code.md
    Created .kilo/agents/devops.md
    ...

============================================================
  Personas swapped successfully!
============================================================

  Active personas: Software Engineer (Fullstack), DevOps Engineer
```

---

## `prompticorn update`

Update individual configuration options without re-running the full `init` flow.
An interactive menu lists each editable option with its current value; modified
options are tagged `[changed]` in green. Changes are only written when you choose
**Save & Exit**.

Editable options include:
- Repository type
- Language
- Runtime version
- Package manager
- Test framework
- Linter
- Formatter
- Coverage targets

A configuration must already exist; otherwise the command tells you to run
`prompticorn init` first.

**Usage:**
```bash
prompticorn update
```

**Example output (after saving):**
```
============================================================
  Configuration saved!
============================================================
```

---

## `prompticorn build`

Regenerate configuration for the currently selected tool.

Unlike `switch`, this does not change which tool is selected and does not remove
another tool's files — it rebuilds what is already configured. It then compares
the result against `.prompticorn/prompticorn.lock` and reports any drift.

```bash
prompticorn build
prompticorn build --frozen
```

`--frozen` writes nothing to the lock and treats any divergence as an error.
That is the mode for CI: it answers "would this build differ from what was
committed?" without quietly making the answer no. A frozen build also uses the
commits the lock recorded for git sources, so it needs no network once they are
cached.

Without `--frozen`, ordinary drift — you edited the manifest, or upgraded an
artifact — is re-locked for you. **Suspicious drift is not**: content that
changed under a pinned version, or a git tag that was moved to a different
commit. Those are reported and the lock is left alone, because re-locking is
exactly how they would be accepted. Investigate, then run `prompticorn lock`
deliberately.

| Code | Meaning |
|---|---|
| `0` | Clean, or ordinary drift was re-locked |
| `1` | The lock and reality diverge (`--frozen`), or suspicious drift was found |
| `3` | The lock is unusable |

A project with no lock is not an error. It has simply not opted in yet, and
`build` says so rather than failing.

---

## `prompticorn lock`

Resolve the manifest and write `.prompticorn/prompticorn.lock`.

```bash
prompticorn lock
```

The lock records what this project resolved to: artifact versions and digests,
every content unit with the layer that supplied it, and the digest of each
generated file. A later `build`, `verify` or `regenerate` compares against it,
which is how a source that changed underneath you becomes visible instead of
silent.

Commit the lock. Re-running with nothing changed rewrites nothing — a committed
generated file that churns on every run is one reviewers stop reading.

| Code | Meaning |
|---|---|
| `0` | Lock written, or already up to date |
| `3` | An existing lock is unusable — corrupt, or from a newer `prompticorn` |

---

## `prompticorn verify`

Check that generated output still matches the lock, and that nothing extra
exists. Writes nothing.

```bash
prompticorn verify
```

This is the CI gate that makes generated output trustworthy. It reports every
finding, not just the first, and it fails on files the lock does not know
about — without that, an extra agent dropped into `.claude/agents/` would pass
unnoticed.

| Code | Meaning |
|---|---|
| `0` | Clean: outputs match the lock and nothing extra exists |
| `1` | Outputs are missing, or files exist that the lock does not know about |
| `3` | The lock is unusable |
| `4` | A generated file was modified by hand |

Digests cover the file body with the provenance header stripped, so a version
bump that changed no content does not read as a modified file.

---

## `prompticorn regenerate`

Rebuild the generated tree from the lock, discarding whatever is there now.

```bash
prompticorn regenerate
```

This is the answer to a hand-edited generated file: recompile, don't edit. It
deletes the directories the selected tool owns, rebuilds them, and checks the
result against the lock. A rogue file is removed, an edit is overwritten, a
deleted tree is restored.

Unlike `build`, **nothing is re-resolved and nothing is written to the lock**.
If the sources no longer match what the lock recorded, the rebuild is refused
before anything is deleted, because rebuilding from moved sources would produce
a tree the lock does not describe.

| Code | Meaning |
|---|---|
| `0` | The tree was rebuilt and matches the lock |
| `1` | The sources moved, so nothing was regenerated |
| `3` | There is no lock, or it is unusable |
| `4` | The rebuild did not reproduce the lock — a defect; please report it |

See [GENERATED_OUTPUT.md](./GENERATED_OUTPUT.md) for the full recovery story.

---

## `prompticorn upgrade`

Re-resolve the project, show what would change, then apply it.

```bash
prompticorn upgrade --dry-run          # show the diff, write nothing
prompticorn upgrade                    # show the diff, ask, apply
prompticorn upgrade --yes              # apply without asking
prompticorn upgrade --to 1.2.0         # a specific version inside the declared range
prompticorn upgrade --to ns/name@1.2.0 # one artifact only
```

The diff is the one `build` prints: artifacts and their version transitions,
and a flagged finding for any unit whose content changed under an unchanged
version. That last kind is shown but never applied; investigate it, then run
`prompticorn lock`.

**Atomic.** The generated tree and the lock land together or not at all. The
paths are snapshotted first; if the builder, the verification or a write fails
or is interrupted, they are restored byte for byte. The tree is also verified
against the new lock before anything is committed. A hard kill (SIGKILL, power
loss) mid-commit is not recovered.

`--dry-run` exits 0 even when there is drift, unlike `build --frozen`, which
exits 1. `--to` is checked against the manifest's declared range and never edits
the manifest. Local-directory sources need no network.

| Code | Meaning |
|---|---|
| `0` | Applied, already up to date, or a dry run |
| `1` | Suspicious drift refused, confirmation declined, or the upgrade failed and was rolled back |
| `3` | There is no lock, or it is unusable |
| `5` | A declared source could not supply an artifact |

### `prompticorn upgrade --all`

```bash
prompticorn upgrade --all --dry-run                 # per-repo diff, writes nothing
prompticorn upgrade --all                           # combined diff, one confirmation
prompticorn upgrade --all --yes --filter 'svc-*'    # only matching repositories
prompticorn upgrade --all --yes --format json       # one machine-readable summary
```

Iterates the repositories in the machine-local install index, re-resolves each,
shows a combined diff, and applies on confirmation. `--to` cannot be combined
with `--all`.

- **One failure does not stop the rest.** A repository that cannot be read,
  resolved or built is reported and skipped; each one that is applied is atomic
  on its own, so a repository that fails part way is restored before the next
  starts. Content changed under an unchanged version counts as a failure for
  that repository.
- **Missing repositories** are reported and, on confirmation (or `--yes`),
  removed from the index. They are not failures.
- **Exit code** is non-zero if any repository failed. `--filter` matches a
  repository's full path or its directory name.
- **`--format json`** prints only JSON on stdout (`dry_run`, `summary`,
  `filtered_out`, `pruned`, and one entry per repository with `status`, `detail`
  and `diff`); prompts go to stderr.

The index is filled by `prompticorn status`. An entry that holds only a relative
path cannot be located from another directory and is reported as skipped.


---

## `prompticorn rollback`

Return to the previous lock and regenerate the tree it describes.

```bash
prompticorn rollback
```

Whenever the lock is replaced (by `upgrade`, `lock` or `build`), the one before
it is kept at `.prompticorn/prompticorn.lock.prev`. That is one generation, not a
history. `rollback` runs `regenerate` from it and then makes it the current lock;
there is no second build path.

- **Refuses like `regenerate`.** If the sources no longer match the previous lock
  it fails with the drift explanation and changes nothing.
- **Atomic**, using the same mechanism as `upgrade`.
- **One step.** The previous lock is consumed, so a second `rollback` says there
  is nothing further to roll back to rather than undoing the first.
- **Offline.** Nothing is re-resolved.

Add `.prompticorn/prompticorn.lock.prev` to your project's `.gitignore`: it is
local state, unlike the lock itself. `verify` ignores it.

| Code | Meaning |
|---|---|
| `0` | Rolled back; the tree matches the previous lock |
| `1` | Nothing to roll back to, or the sources moved so it was refused |
| `3` | The previous lock is unusable |
| `4` | The rebuild did not reproduce the previous lock (a defect) |
| `5` | An artifact the previous lock pins could not be obtained |

---

## Overriding bundled content

Put a file in `.prompticorn/content/`, laid out like the bundled library, and it
replaces the bundled unit of the same name for this project:

```text
.prompticorn/content/skills/api-versioning-strategy/minimal/SKILL.md
```

The whole file wins; nothing is merged. Everything you do not override still
comes from the library. Commit the directory — it is part of the project, so the
override resolves the same way on every checkout, and the lock records that the
`project` layer supplied it.

Layers, highest precedence first:

| Layer | Where | On by default |
|---|---|---|
| `user` | `~/.prompticorn/content/` | **No** — see below |
| `project` | `.prompticorn/content/` | Yes, when the directory exists |
| `team`, `org` | Reserved for plugins | Empty unless a provider is installed |
| `builtin` | The bundled library | Always |

**The user layer is off unless `PROMPTICORN_USER_LAYER=1` is set.** Its content
lives on one machine and is not committed, so an override there changes the
lock in a way no teammate can reproduce — on their machine it would read as
content changed under a pinned version, which `build` refuses. Enable it only
for output you intend to keep local.

Additional layers can be registered by a package under the
`prompticorn.layer_providers` entry point, without changes to prompticorn itself.

---

## Artifact sources

Artifacts can come from somewhere other than the bundled library. Declare the
source under `sources:` and name it from an artifact:

```yaml
version: '2.0'
sources:
  - name: house
    type: git
    url: git@github.com:acme/prompts.git
  - name: shared
    type: local-dir
    path: ../prompt-registry          # relative to this project
artifacts:
  - name: local/house-standards
    version: ">=2.0.0,<3.0.0"
    source: house
```

| Type | Location key | Notes |
|---|---|---|
| `builtin` | — | The bundled library. The default when an artifact names no source. |
| `git` | `url` | Versions are tags named like `local/house-standards@2.1.0`. Authenticates however your git already does. |
| `local-dir` | `path` | A directory laid out as `<namespace>/<name>/<version>/`. |

**For git sources the lock records the commit, not the tag.** Tags can be moved
upstream; a commit cannot. If a version's tag later points somewhere else,
`prompticorn build` reports it as suspicious drift instead of following it, and
a build pinned to the recorded commit keeps working — offline, once cached.

---

## Configuration file

Configuration is stored in `.prompticorn/.prompticorn.yaml`. Key sections:

```yaml
repository:
  type: single_language        # or multi_language_monorepo, mixed

variant: minimal               # or verbose

active_personas:
  - software_engineer
  - devops_engineer

ai_tool: kilo-ide              # last selected AI tool (set by init/switch)

spec:                          # single-language spec (a list for monorepos)
  language: python
  runtime: "3.12"
  package_manager: uv
  test_framework: pytest
  linter: [ruff]
  formatter: [ruff]
  coverage: ...

project:
  layout_style: flat           # flat (default) or src
  database: PostgreSQL
  orm: SQLAlchemy
  error_handling: Exceptions
  commit_style: Conventional Commits
  pr_size: "400"
  deploy_target: AWS Lambda
```

Per-language source-tree layouts are defined in
`prompticorn/configurations/source_layouts.yaml` and rendered into the generated
core conventions based on `project.layout_style`.

---

## Exit codes

- `0`: Success.
- `1`: Error (for example, registry failed to load, or validation found issues).

Interactive commands raise a Click abort when the configuration is missing or
when you cancel the operation (Ctrl+C / Esc).

`build`, `lock`, `verify` and `regenerate` return a documented contract that CI
scripts can branch on:

| Code | Meaning |
|---|---|
| `0` | Clean |
| `1` | The lock and reality diverge |
| `3` | The lock is unusable — corrupt, or written by a newer `prompticorn` |
| `4` | A generated file was modified by hand |
| `5` | A declared source could not supply what was asked for |

`2` is never returned by any of them. `click` uses it for usage errors, and a
tampering signal that also fires on a mistyped flag is one people learn to
ignore.

`5` is separate from `1` on purpose. An unreachable remote, a version no longer
published, or content that does not match its digest means nothing was compared,
so it is not a finding about your project — and a CI gate that cannot tell a
network blip from real drift either blocks on every blip or learns to retry past
the drift. A corrupt lock outranks it: a lock that cannot be read is `3` whether
or not the sources are reachable.

A build or `regenerate` pinned to a lock never resolves something else to get
past `5`. If the pinned artifact is neither cached on this machine nor
obtainable from its source, the command fails and says the lock cannot be
satisfied offline, because the alternative would be reporting success for a
build the lock does not describe.

---

## Quick reference

| Command | Description | Interactive |
|---------|-------------|-------------|
| `prompticorn init` | Initialize configuration and generate tool files | Yes |
| `prompticorn list` | List discovered agents, subagents, and variants | No |
| `prompticorn validate` | Validate the bundled agents registry structure | No |
| `prompticorn switch [TOOL]` | Switch AI tool and regenerate configs | Optional |
| `prompticorn swap` | Change active personas and regenerate configs | Yes |
| `prompticorn update` | Edit individual config options | Yes |
| `prompticorn build` | Rebuild the selected tool's config and check it against the lock | No |
| `prompticorn lock` | Write `.prompticorn/prompticorn.lock` | No |
| `prompticorn verify` | Check generated output against the lock; writes nothing | No |
| `prompticorn regenerate` | Rebuild the generated tree from the lock | No |
