<!-- prompticorn: unit=agent/refactor layer=builtin version=0.0.0-dev.0 digest=8f909b831a1d513806d4778fc2cb8987604fad17383e044333d41252aec36c52 -->
# Technical Debt Cleanup Workflow
name: "tech-debt-cleanup-maintenance"

**Version:** 1.0  
**Cadence:** Monthly (Second Thursday)  
**Owner:** Engineering Team  
**Status:** Active

---

## Quick Reference

Every search below runs over the project's own source directories (written
`<src>` here) with tools that work in any language: `git grep` for markers and a
**complexity analyser** for long or tangled functions. Run them from the
repository root:

```bash
cd "$(git rev-parse --show-toplevel)"
```

### Monthly Tech Debt Review (2 hours)

```bash
# 1. TODO and FIXME comments
git grep -nE "TODO|FIXME" -- <src> > debt-todos.txt

# 2. Hacks and workarounds
git grep -nE "HACK|XXX|KLUDGE" -- <src> > debt-hacks.txt

# 3. Long and complex functions (any language lizard supports)
lizard <src> --CCN 10 --length 50 > debt-complexity.txt
```

```bash
# 4. Suppression comments: the markers for the project's language (table
#    below) as fixed strings, one -e per marker
git grep -nF -e "<marker 1>" -e "<marker 2>" -- <src> > debt-suppressions.txt
```

| Ecosystem | Suppression markers | Ecosystem complexity tool |
|-----------|---------------------|---------------------------|
| Python | `type: ignore`, `noqa`, `pragma: no cover` | `radon cc <src> -a` |
| JavaScript/TypeScript | `@ts-ignore`, `@ts-expect-error`, `eslint-disable` | ESLint `complexity` rule |
| Go | `//nolint` | `gocyclo -over 10 .` |
| Rust | `#[allow(`, `unsafe {` | `clippy::cognitive_complexity` |
| Java | `@SuppressWarnings` | PMD `CyclomaticComplexity` |
| C# | `#pragma warning disable`, `SuppressMessage` | Roslyn code metrics |

Review all generated files and categorize each finding.

---

## What Counts as Technical Debt

**High Priority (Fix Soon):**
- Commented-out code blocks (remove them!)
- Lint or type suppressions without explanation
- Hardcoded values (should be config)
- Swallowed exceptions / ignored errors (silent failures)
- TODOs blocking release
- Known memory leaks or performance issues

**Medium Priority (Schedule Cleanup):**
- Complex functions (> 50 lines)
- High cyclomatic complexity (> 10)
- Duplicate code (DRY violations)
- Outdated comments
- Missing documentation on public functions

**Low Priority (Nice to Have):**
- Style improvements
- Naming clarity
- Refactoring for readability
- Test organization
- Documentation polish

---

## Tech Debt Tracking

### Inventory Template

```markdown
# Tech Debt Inventory - [Month YYYY]

## High Priority (This Quarter)
- [ ] **[Short description of the cleanup]** ([size], [estimate])
  - File: path/to/file:line
  - Description: [what the debt is and why it exists]
  - Effort: [15 min / 1 hour / 1 day]
  - Impact: [Cleaner code / Better type safety / ...]
  - Owner: [name or team]

## Medium Priority (This Year)
- [Refactor large functions in path/to/module]
- [Add missing documentation (N public functions)]
- [Consolidate duplicate helpers (N locations)]

## Low Priority (Ongoing)
- Style improvements
- Test organization
- Performance micro-optimizations
```

---

## Monthly Review Process (2 hours)

### Step 1: Search for Debt (30 min)

Run the searches in the Quick Reference, then look for:
- **Commented-out code:** comment lines that contain assignments, calls or
  control flow. The linter often has a rule for this (ruff `ERA001`, ESLint
  `no-warning-comments` for markers, SonarQube "commented-out code").
- **Long functions:** `lizard <src> --length 50`
- **High complexity:** `lizard <src> --CCN 10`, or the ecosystem tool from the
  table

### Step 2: Categorize (30 min)

For each item found:

```
CATEGORY: [High/Medium/Low]
LOCATION: [file:line]
TYPE: [Commented code / TODO / Suppression / Complexity / Duplication / Other]
EFFORT: [15 min / 1 hour / 2 hours / 1 day / Unknown]
IMPACT: [Code quality / Type safety / Performance / Maintainability]
BLOCKER: [Yes/No] - Does this block a release?
OWNER: [Name or team]
```

### Step 3: Prioritize (30 min)

Sort by:
1. Blocking issues (must fix for release)
2. High impact + low effort
3. High priority + medium effort
4. Medium priority + low effort
5. Everything else

### Step 4: Create Tasks (30 min)

Create one issue per cleanup in the team's tracker, for example:

```bash
gh issue create --title "Remove commented-out code in <file>" \
  --body "Remove N lines of dead code (<file>:<start>-<end>).

  Type: Code cleanup
  Effort: 15 minutes
  Priority: Medium"
```

---

## Common Debt Patterns

### Pattern 1: Commented Code
Old implementations left in comments next to the live one.

**Cleanup:** Delete. If you need history, it's in git.

### Pattern 2: Suppression Without Reason
A `type: ignore`, `@ts-ignore`, `//nolint`, `#[allow(...)]` or
`@SuppressWarnings` with no explanation of why the check is wrong here.

**Cleanup:** Fix the underlying issue, or narrow the suppression to the specific
rule and add a comment explaining why it is needed.

### Pattern 3: Hardcoded Configuration
Retry counts, timeouts, URLs and credentials written as literals in code.

**Cleanup:** Move them to the project's configuration mechanism (environment
variables, a settings module or config file), with defaults only for values that
are safe to default and secrets always injected from the environment.

### Pattern 4: Silent Error Handling
A broad `catch`/`except` that does nothing, or an error return that is
discarded.

**Cleanup:** Catch the specific error, log it with context, and re-raise or
handle it explicitly.

### Pattern 5: Code Duplication
The same few lines repeated in several places, drifting apart over time.

**Cleanup:** Extract a helper function, reuse everywhere.

---

## Decision Tree

**Is this blocking a release?**
- YES: Fix immediately (P0)
- NO: Schedule appropriately

**High impact + Low effort?**
- YES: Do it now
- NO: Schedule for next sprint

**Comments or commented code?**
- YES: Delete immediately (git has history)
- NO: Keep if non-obvious

**Suppression without explanation?**
- YES: Add explanation or fix
- NO: Good as-is

**Duplicate code?**
- YES: Extract and reuse
- NO: Continue

---

## Tech Debt Reduction Goals

Set goals per quarter from the inventory, for example:

**This quarter:**
- [ ] Remove all commented-out code
- [ ] Explain or fix every suppression comment
- [ ] Move all hardcoded config to settings
- [ ] Bring every function under the agreed length limit
- [ ] Reduce average complexity to < 5

**Next quarter:**
- [ ] Reach the team's type-checking strictness goal
- [ ] Document all complex algorithms
- [ ] Documentation on every public API

---

## Monthly Report Template

```markdown
# Tech Debt Cleanup Report - [Month YYYY]

## Summary
- Total items found: X
- Cleaned up: X
- Remaining: X
- Trend: [Improving / Stable / Worsening]

## Cleanups This Month
- [Item 1] (15 min) ✅
- [Item 2] (1 hour) ✅

## Remaining High Priority
- [Item 3] (2 hours)
- [Item 4] (4 hours)

## Metrics
- Total debt time estimate: X hours
- Suppression count: X
- Functions over complexity limit: X

## Next Month Focus
- [Focus area 1]
- [Focus area 2]
```