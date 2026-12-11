# Code Quality Workflow
name: "code-quality-maintenance"

**Version:** 1.0

Run every check from the repository root (`cd "$(git rev-parse --show-toplevel)"`)
with the project's own formatter, linter, type checker and test runner, the same
commands CI runs.

| Ecosystem | Format | Lint | Type check | Test |
|-----------|--------|------|------------|------|
| Python | `ruff format .` / `black .` | `ruff check --fix .` | `pyright` / `mypy` | `pytest -q` |
| JavaScript/TypeScript | `prettier --write .` | `eslint --fix .` | `tsc --noEmit` | `npm test` |
| Go | `gofmt -w .` | `golangci-lint run` | `go vet ./...` | `go test ./...` |
| Rust | `cargo fmt` | `cargo clippy -- -D warnings` | (compiler) | `cargo test` |
| Java (Maven) | `mvn spotless:apply` | `mvn checkstyle:check` | (compiler) | `mvn test` |

### Pre-Commit Checks (Automated)
Run format, lint (with auto-fix), type check and the fast tests from a
pre-commit hook (`pre-commit`, husky + lint-staged, lefthook, or `.git/hooks`).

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
