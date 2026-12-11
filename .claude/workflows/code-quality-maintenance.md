<!-- prompticorn: unit=agent/refactor layer=builtin version=0.0.0-dev.0 digest=22d0138f50c6f290af4ed3b7175b55deebe9f8ab083f412c61fffefa6476109f -->
# Code Quality Review Workflow
name: "code-quality-maintenance"

**Version:** 1.0  
**Cadence:** Per PR + Weekly Summary  
**Owner:** Engineering Team / Code Reviewers  
**Status:** Active

---

## Quick Reference

Every check below is phrased in terms of the project's own tooling: its
**formatter**, **linter**, **type checker** (or compiler) and **test runner**.
Use the commands and configuration the project already has, the same ones CI
runs, from the repository root:

```bash
cd "$(git rev-parse --show-toplevel)"
```

Identify the ecosystem from the manifest at the root (`pyproject.toml`,
`package.json`, `go.mod`, `Cargo.toml`, `pom.xml`, `*.csproj`). Projects with
more than one ecosystem run each set of checks.

| Ecosystem | Format | Lint | Type check | Test |
|-----------|--------|------|------------|------|
| Python | `ruff format .` / `black .` | `ruff check --fix .` / `flake8` | `pyright` / `mypy` | `pytest -q` |
| JavaScript/TypeScript | `prettier --write .` | `eslint --fix .` | `tsc --noEmit` | `npm test` |
| Go | `gofmt -w .` | `golangci-lint run` | `go vet ./...` | `go test ./...` |
| Rust | `cargo fmt` | `cargo clippy -- -D warnings` | (compiler) | `cargo test` |
| Java (Maven) | `mvn spotless:apply` | `mvn checkstyle:check` / SpotBugs | (compiler) | `mvn test` |
| .NET | `dotnet format` | analyzers via `dotnet build -warnaserror` | (compiler) | `dotnet test` |

### Pre-Commit Checks (Automated)

Run these on every commit from a pre-commit hook (the `pre-commit` framework,
husky + lint-staged, lefthook, or a script in `.git/hooks/pre-commit`):

1. Format
2. Lint, with auto-fix where the linter supports it
3. Type check
4. Fast test suite

### Manual PR Review Checklist

- [ ] Code follows the language's and project's naming conventions
- [ ] No hardcoded secrets or environment-specific values (use config)
- [ ] Tests added or updated
- [ ] Coverage hasn't dropped
- [ ] Public API documented (docstrings / doc comments)
- [ ] No stray debug output (`print`, `console.log`, `fmt.Println`); use the logger
- [ ] Error handling is explicit
- [ ] Code follows existing patterns
- [ ] No lint or type suppressions without an explanation
- [ ] Documentation updated

---

## Code Standards (Per-PR)

### Naming Conventions
Follow the language's idioms and the project's existing code, for example:

| Language | Files | Types / classes | Functions / methods | Constants |
|----------|-------|-----------------|---------------------|-----------|
| Python | `snake_case.py` | `PascalCase` | `snake_case` | `UPPER_SNAKE_CASE` |
| JavaScript/TypeScript | `kebab-case.ts` or `camelCase.ts` (match the repo) | `PascalCase` | `camelCase` | `UPPER_SNAKE_CASE` or `camelCase` |
| Go | `snake_case.go` | `MixedCaps` (exported) / `mixedCaps` | `MixedCaps` / `mixedCaps` | `MixedCaps` |
| Rust | `snake_case.rs` | `PascalCase` | `snake_case` | `UPPER_SNAKE_CASE` |
| Java | `PascalCase.java` | `PascalCase` | `camelCase` | `UPPER_SNAKE_CASE` |

Configuration that varies by environment (URLs, credentials, limits) comes from
the project's configuration mechanism, not literals in code.

### Type Safety
- Public functions have explicit parameter and return types where the language
  allows them to be omitted
- No escape-hatch types (`Any`, `any`, `interface{}`, `Object`, `dynamic`)
  without explicit narrowing
- Run the type checker or compiler at the strictness the project has adopted

### Testing Requirements
- Unit tests: meet the project's coverage threshold (80% is a common floor)
- Integration tests: Cover API contracts
- New code: Must have tests
- Coverage: Don't decrease from PR

### Error Handling
- Never catch every error indiscriminately (bare `except`, `catch (e) {}`,
  ignored `err`)
- Always include context in errors
- Log failures, don't swallow
- Document expected errors

### Documentation
- Public functions: Docstring or doc comment required
- Complex logic: Inline comments explaining WHY
- Anti-patterns: Document why you're not doing it
- Non-obvious choices: Flag with TODO comment

---

## Automated Checks

### Formatter and Linter
Run the formatter, then the linter with auto-fix, using the project's
configuration (`ruff`/`black` settings, `.eslintrc`/`eslint.config.*`,
`.golangci.yml`, `clippy.toml`, `checkstyle.xml`, `.editorconfig`).

**Fail if:**
- Unused imports or variables
- Lines over the project's length limit (after formatting)
- Trailing whitespace or formatting drift
- Any rule the project marks as an error

### Type Checker
Run the type checker or compiler over the whole project, not just changed files.

**Fail if:**
- Any type errors
- Unknown or escape-hatch types without narrowing
- Missing type annotations on public functions (where the language has
  optional typing)

### Tests
Run the full suite with coverage, using the project's test runner and coverage
tool.

**Fail if:**
- Any test failures
- Coverage drops from baseline

---

## Weekly Code Quality Report

**Template:**
```markdown
# Code Quality Summary - Week of YYYY-MM-DD

## Pull Requests Reviewed
- Total: X
- Approved: X
- Requested changes: X
- Issues found: X

## Common Issues This Week
- [Issue type]: X occurrences
- [Issue type]: X occurrences

## Code Standards Compliance
- Type coverage: X%
- Test coverage: X%
- Lint issues: X (fixed)
- Formatting failures: X (fixed)

## Improvements Made
- [Improvement]
- [Improvement]

## Standards Not Met (Follow-up)
- [PR or file needing attention]
- [PR or file needing attention]

## Next Week Focus
- [Focus area]
```

---

## PR Review Workflow

### 1. Automated Checks (5 min)
- [ ] All CI checks green
- [ ] No new lint violations
- [ ] Type checking passes
- [ ] Tests passing
- [ ] Coverage not decreased

### 2. Code Review (10-15 min)
- [ ] Follows naming conventions
- [ ] Type-safe (no escape-hatch types without reason)
- [ ] Includes tests
- [ ] Has docstrings / doc comments where needed
- [ ] Error handling explicit
- [ ] Matches existing patterns
- [ ] No hardcoded config/secrets

### 3. Testing Review (5 min)
- [ ] Unit tests included
- [ ] Edge cases covered
- [ ] Integration tests if needed
- [ ] Coverage meets the project threshold
- [ ] Test names are descriptive

### 4. Documentation (3 min)
- [ ] Docstrings / doc comments on public functions
- [ ] Complex logic explained
- [ ] Dangerous patterns documented
- [ ] README updated if needed

### 5. Approval Decision
- **Approve:** All checks green, code is clear
- **Request Changes:** Specific issues listed
- **Comment:** Questions that need clarification

---

## Common Issues & Fixes

### Missing Type Annotation
Add explicit parameter and return types to public functions, for example
`def validate_user(data: dict) -> User:` in Python or
`function validateUser(data: UserInput): User` in TypeScript.

### Test Coverage Below Threshold
- Add tests for uncovered lines
- Use the coverage tool's missing-lines report to identify gaps
- Test error paths, not just happy path

### Hardcoded Configuration
Move secrets and environment-specific values out of source and read them from
the environment or the project's settings layer (`os.environ`,
`process.env`, `os.Getenv`, `std::env::var`, Spring `@Value`,
`IConfiguration`).

### Unused Import
Remove it; the linter will flag it and usually auto-fix it.

---

## When to Request Changes vs Approve

### Request Changes (Author needs to revise)
- Missing required tests
- Type errors or missing annotations
- Coverage decreased
- Code doesn't follow conventions
- Unsafe error handling
- Hardcoded secrets/config

### Approve (Author may merge)
- All automated checks pass
- Code clear and follows standards
- Tests comprehensive
- Documentation complete
- No unresolved conversations

### Comment (Discussion, no block)
- "Consider X for readability"
- "Alternative approach: Y"
- "Related: see PR #123"