# Security Audit Workflow
name: "security-audit-maintenance"

**Version:** 1.0

### Monthly Security Audit (2 hours)

Run from the repository root (`cd "$(git rev-parse --show-toplevel)"`) with the
scanners that fit the project's language:

| Ecosystem | Dependency audit | Static security scan | Type / strictness check |
|-----------|------------------|----------------------|-------------------------|
| Python | `pip-audit --desc` | `bandit -r <src>` | `pyright` / `mypy --strict` |
| JavaScript/TypeScript | `npm audit` | `semgrep --config auto` / `eslint-plugin-security` | `tsc --noEmit` (strict) |
| Go | `govulncheck ./...` | `gosec ./...` | `go vet ./...` |
| Rust | `cargo audit` | `cargo clippy -- -D warnings` | (compiler) |
| Java | OWASP `dependency-check` | SpotBugs + Find Security Bugs | (compiler) |

1. Audit dependencies for known vulnerabilities.
2. Run a static security scan over the source tree.
3. Run the strictest type or vet check the project supports.
4. Scan for committed secrets (`gitleaks detect` or `detect-secrets scan`).
5. Save each report and triage findings by severity.
