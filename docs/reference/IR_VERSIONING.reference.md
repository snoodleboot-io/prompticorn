# Agent IR Versioning and Compatibility Policy

The Agent IR (`prompticorn/ir/`) carries an explicit `ir_version`. This page is
the contract between authors of artifacts and the prompticorn that loads them.

## The version

`ir_version` is `MAJOR.MINOR` (for example `1.0`). There is no patch component:
a change that is not visible in the schema is not an IR change.

- Every IR model (`Agent`, `Skill`, `Workflow`, `Tool`, `Rules`, `Project`)
  has an `ir_version` field, so it is present on every serialised IR.
- **Absent means v1.0 by definition.** Content written before versioning keeps
  loading, and its generated output does not change.
- Authored documents declare it in frontmatter: `ir_version: "1.0"`. YAML
  numbers (`1`, `1.0`) are accepted and normalised to a string.
- The version this build implements is `IRVersion.current()` (1.0).

## What the loader does

The check runs when content is loaded (`SkillLoader`, `WorkflowLoader`, and
`ComponentLoader` for the agent, skills, and workflow documents).

| Declared vs. this build | Result |
|---|---|
| Same major, same or older minor | Loads. Unknown fields are **rejected** (`UnknownIRFieldError`). |
| Same major, newer minor | Loads with **one** `IRCompatibilityWarning` per document, not one per field. Unknown fields are **carried through** unchanged on the model, never dropped. |
| Different major (older or newer) | Fails with `IncompatibleIRVersionError`, which names the artifact (the load `source`), the declared version, and the supported version. |
| Malformed value | Fails with `InvalidIRVersionError`. |

Unknown fields are never silently discarded. They are either accepted under
the rules above or rejected. The one exception is **authoring metadata**
(`category`, `tags`, `version`, `type`, `variant`, `agent`, `languages`,
`related_workflows`, `when_to_use`, `minimal`, and the cross-reference keys
`subagents`, `skills`, `workflows`, `tools`, `mode`, `permissions` that
bundled skills and workflows already carry): documented, accepted, and not
part of the IR. Adding a name to that list is itself a policy change.

A builder or tool that does not understand a carried-through field must ignore
it consciously. It must not claim to have honoured it.

## What may be added in a minor (backward-compatible)

A document written for 1.N must still be correct input for a 1.(N+M) reader,
and a 1.(N+M) document degrades gracefully on a 1.N reader. So a minor may:

- add an **optional** field with a default;
- add a new optional model;
- add a new permitted value to an open string field (for example a new agent
  `mode` that older readers treat as informational);
- add a new authoring-metadata key.

## What forces a major

Anything that can make an old reader mis-handle content without noticing, or
make existing content mean something different:

- removing or renaming a field;
- changing a field's type or meaning, or narrowing its accepted values;
- making an optional field required;
- changing the default of an existing field;
- changing how units are resolved, merged, or ordered;
- changing the meaning of `ir_version` itself.

A major bump is a deliberate break. There is no automatic migration across
majors: the artifact is republished against the new major.

## Checklist for IR changes

1. Is the change in the "minor" list above? If not, it is a major.
2. Update the supported version in `IRVersion.current()` and this page.
3. Add a fixture proving older content still loads and the new field is
   either defaulted or carried through.

## Not covered

The **artifact** version (semver, `prompticorn/artifact/`) is independent of
`ir_version`. An artifact at 3.2.1 may declare `ir_version: "1.0"`.
IR compatibility is checked by `prompticorn artifact validate`.
