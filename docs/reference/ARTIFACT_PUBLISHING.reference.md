# Authoring and Publishing Artifacts

Commands: `prompticorn artifact init | validate | list | generate` and
`prompticorn publish`. Python API for build scripts: `prompticorn.api`.

## Flow

```bash
prompticorn artifact init acme/house-standards          # scaffold ./house-standards
prompticorn artifact validate ./house-standards         # schema, units, patches, IR, requires, slots
prompticorn publish ./house-standards --to git:git@host:org/artifacts.git
```

Consumers declare the source in `.prompticorn.yaml` (`sources:`) and the
artifact under `artifacts:`; the lock pins the commit and digest.

## Artifact tree

```
artifact.yaml                 name, version, ir_version, description, requires
agents/<name>/prompt.md       units, laid out as the bundled content is
skills/<name>/<variant>/SKILL.md
workflows/<name>/<variant>/workflow.md
configurations/patches.yaml   optional: patches (PRO-119)
configurations/slots.yaml     optional: slot declarations (PRO-118)
```

`artifact.yaml` keys are closed: unknown keys are errors. `requires` takes
`ir` and/or `prompticorn` version ranges. The published copy gains a `digest`.

Only files that make up units are published. A stray file in the authoring tree
is not published, so everything published is covered by the digest.

## What `validate` checks

| Code | Meaning |
|---|---|
| `bad-schema` | `artifact.yaml`, patches or slots malformed; unknown manifest or agent fields |
| `unknown-unit-kind` | a top-level directory that is not a unit kind |
| `invalid-unit` | a file whose name is not an addressable unit id |
| `unresolved-patch-target` | a patch glob matching nothing (in the artifact or bundled content), or a missing/ambiguous anchor heading |
| `incompatible-ir` | `ir_version` of the artifact or a unit has an incompatible major (a newer minor is a warning); see `IR_VERSIONING.reference.md` |
| `incompatible-requires` | `requires.ir` or `requires.prompticorn` excludes this build |
| `slot-mismatch` | a declared slot is absent from its unit, or a unit uses an undeclared slot |
| `unsafe-path` | a symlink in the tree |

Errors fail the command (exit 1) and block `publish`. There is no flag that
publishes an invalid artifact; `--force` only allows overwriting a version.

## Publishing

`--to` accepts `git:<url>`, `dir:<path>`, a source name from the manifest, an
existing directory (a git repository is treated as git, otherwise as a
local-directory source), or a git URL.

* Local directory: written to `<root>/<namespace>/<name>/<version>/`, via a
  staging directory and a rename, so a failed publish leaves nothing half-written.
* Git: the tree is committed at `<namespace>/<name>/<version>/` and tagged
  `<namespace>/<name>@<version>`, then branch and tag are pushed atomically.
  Authentication is whatever your git already does.

**Versions are immutable.** Publishing an existing version fails and names
`--force`. With `--force` the version is overwritten (and the tag moved);
consumers pinned to the old digest or commit will then fail verification or see
a moved ref. Prefer a new version.

## Trust levels

These are different and are shown differently in `artifact list`.

| | Declarative artifact | Entry-point provider |
|---|---|---|
| What it is | Data: `artifact.yaml` plus markdown/YAML units | Python code, registered in the `prompticorn.artifact_providers` entry-point group |
| Executes code | No | Yes, when imported |
| Verification | Content digest, checked on every fetch and pinned in the lock | None; a digest cannot vouch for code you install |
| Trust required | Read the prompt text, as for any prompt | The same as any installed dependency |

A declarative artifact cannot compromise your machine by being fetched: nothing
in it runs. It can still contain misleading prompt text, so review artifacts
from sources you do not control.

A provider runs with your privileges. `artifact list` reads package metadata
only and never imports providers. A provider is loaded only by
`prompticorn artifact generate <name> --out <dir>`, which names it, warns, and
writes a normal declarative tree that you then validate and publish.

Writing a provider:

```python
from pathlib import Path
from prompticorn import api
from prompticorn.publish.artifact_provider import ArtifactProvider

class WikiProvider(ArtifactProvider):
    def generate(self, output: Path) -> None:
        # write artifact.yaml, then:
        api.add_agent("wiki", description="...", prompt="...", root=output)
```

```toml
[project.entry-points."prompticorn.artifact_providers"]
wiki = "acme_prompts.provider:WikiProvider"
```

## Input handling

Everything that reaches git or the filesystem while publishing is validated
first: the remote (no leading `-`, no whitespace or control characters, no
command-executing transports such as `ext::`), tags and branches (strict
charset, no `..`), and names (lowercase artifact-id grammar). Positional
arguments follow `--`, the remote is given to git once and later commands use
the clone's `origin`, and every path is resolved and checked to be inside its
root (symlinks are refused). These follow the PRO-163 findings on `GitSource`.
