# Dependency Update Workflow
name: "dependency-update-maintenance"

**Version:** 1.0

Run every step from the repository root (`cd "$(git rev-parse --show-toplevel)"`)
with the project's own package manager, manifest, lockfile, and test runner.

| Ecosystem | List outdated | Upgrade | Audit | Manifest + lockfile |
|-----------|---------------|---------|-------|---------------------|
| Python (uv) | `uv pip list --outdated` | `uv lock --upgrade && uv sync` | `pip-audit` | `pyproject.toml`, `uv.lock` |
| Node (npm) | `npm outdated` | `npm update` | `npm audit` | `package.json`, `package-lock.json` |
| Go | `go list -m -u all` | `go get -u ./... && go mod tidy` | `govulncheck ./...` | `go.mod`, `go.sum` |
| Rust | `cargo outdated` | `cargo update` | `cargo audit` | `Cargo.toml`, `Cargo.lock` |
| Java (Maven) | `mvn versions:display-dependency-updates` | `mvn versions:use-latest-releases` | OWASP `dependency-check` | `pom.xml` |

### Weekly Dependency Check
1. List outdated dependencies with the package manager.
2. Separate major version bumps (possible breaking changes) from minor and patch.

### Monthly Security Audit
Run the ecosystem's vulnerability audit and triage every finding.

### Update
1. Upgrade dependencies and regenerate the lockfile.
2. Run the full test suite, with coverage if the project measures it.
3. If tests pass, commit the manifest and lockfile together:
   `git commit -m "chore(deps): update dependencies"`
