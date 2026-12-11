# Tech Debt Cleanup Workflow
name: "tech-debt-cleanup-maintenance"

**Version:** 1.0

### Monthly Tech Debt Review (2 hours)

Run from the repository root (`cd "$(git rev-parse --show-toplevel)"`) over the
project's source directories (`<src>`):

```bash
# Debt markers, in every language git tracks
git grep -nE "TODO|FIXME|HACK|XXX|KLUDGE" -- <src> > debt-markers.txt
```

Then search (`git grep -nF -e "<marker>" -- <src>`) for the suppression
comments the project's language uses:

| Ecosystem | Suppressions to review |
|-----------|------------------------|
| Python | `# type: ignore`, `# noqa`, `# pragma: no cover` |
| JavaScript/TypeScript | `@ts-ignore`, `@ts-expect-error`, `eslint-disable` |
| Go | `//nolint` |
| Rust | `#[allow(`, `unsafe` blocks |
| Java | `@SuppressWarnings` |
| C# | `#pragma warning disable` |

Add `lizard <src>` (or the ecosystem's complexity tool) for over-long and
over-complex functions, then review every finding and categorize it.
