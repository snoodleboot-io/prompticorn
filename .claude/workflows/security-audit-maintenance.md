<!-- prompticorn: unit=agent/security layer=builtin version=0.0.0-dev.0 digest=1dbc4e8e8d43f3e87cae369601cbb50fbfabb435be7bccfbe5070779450f24c9 -->
# Security Audit Workflow
name: "security-audit-maintenance"

**Version:** 1.0  
**Cadence:** Monthly (First Wednesday)  
**Owner:** Security Team / Engineering  
**Status:** Active

---

## Quick Reference

Every check is phrased in terms of the project's own tooling. Run them from
the repository root:

```bash
cd "$(git rev-parse --show-toplevel)"
```

| Ecosystem | Dependency audit | Static security scan | Type / strictness check |
|-----------|------------------|----------------------|-------------------------|
| Python | `pip-audit --desc` | `bandit -r <src> -f json` | `pyright` / `mypy --strict` |
| JavaScript/TypeScript | `npm audit` (or `pnpm audit`, `yarn npm audit`) | `semgrep --config auto` / `eslint-plugin-security` | `tsc --noEmit` with `strict: true` |
| Go | `govulncheck ./...` | `gosec ./...` | `go vet ./...`, `staticcheck ./...` |
| Rust | `cargo audit` | `cargo clippy -- -D warnings` | (compiler) |
| Java | OWASP `dependency-check` | SpotBugs + Find Security Bugs | (compiler, `-Werror`) |
| .NET | `dotnet list package --vulnerable` | Security Code Scan / Roslyn analyzers | nullable reference types enabled |

Secrets scanning is language-independent: `gitleaks detect` or
`detect-secrets scan --baseline .secrets.baseline`.

### Monthly Security Audit (2 hours)
1. Dependency audit, saved to `security-report-deps.*`
2. Static security scan, saved to `security-report-code.*`
3. Type / strictness check
4. Secrets scan

---

## Areas to Check

### 1. Dependencies (10 min)
**Tool:** the ecosystem's dependency auditor (see table above)

**What to look for:**
- CVEs with CVSS score > 5.0 (medium or higher)
- Critical vulnerabilities (CVSS 9+) = immediate action
- Check affected version ranges
- Verify project version is affected

**Action:**
- P0 (Critical): Update immediately, commit, deploy
- P1 (High): Update in next release cycle
- P2 (Medium): Include in monthly dependency update
- P3 (Low): Document and defer

### 2. Code Security (15 min)
**Tool:** the ecosystem's static security scanner, run over the source tree

**What to look for:**
- Hardcoded secrets (API keys, passwords)
- Unsafe SQL construction
- Insecure deserialization
- Insecure random generation
- Dynamic code execution (`eval`, `exec`, `Function(...)`, reflection on input)

**Action:**
- Hardcoded secrets: Remove immediately, use env vars or a secret store
- SQL injection risks: Use parameterized queries
- Unsafe deserialization: Use safe parsers
- Other issues: Fix per severity

### 3. Type Safety (10 min)
**Tool:** the strictest type checker or vet the project supports

**What to look for:**
- Type-check suppressions (`# type: ignore`, `@ts-ignore`, `//nolint`) — should be rare
- Escape-hatch types (`Any`, `any`, `interface{}`, `object`) where a specific type fits
- Type coercion without validation
- Unchecked external input

**Action:**
- Remove unnecessary suppressions
- Replace escape-hatch types with specific types
- Add input validation where needed

### 4. Secrets Detection (5 min)
**Tool:** `gitleaks detect` or `detect-secrets scan --baseline .secrets.baseline`

**What to look for:**
- API keys in code
- Passwords in comments
- Private keys
- Auth tokens

**Action:**
- Move to an untracked `.env` or a secret manager (never commit)
- Read them from the environment in code
- Rotate exposed keys immediately
- Update the scanner baseline after fixing

---

## Monthly Audit Report Template

```markdown
# Security Audit Report
**Date:** YYYY-MM-DD
**Auditor:** [Name]

## Summary
- Critical vulnerabilities: X
- High vulnerabilities: X
- Medium vulnerabilities: X
- Code issues found: X
- Status: ✅ PASS / ⚠️ ACTION NEEDED

## Findings

### Dependency Vulnerabilities
[List any CVEs found]

### Code Security Issues
[List any static-scan findings]

### Type Safety Issues
[List any type errors]

### Secrets Detected
[List any secrets found]

## Actions Taken
- [Action 1]
- [Action 2]

## Recommendations
- [Recommendation 1]
- [Recommendation 2]

## Next Audit
[Date of next audit]
```

---

## Decision Tree

**Critical vulnerability found?**
- YES: Update immediately, test, deploy same day
- NO: Continue to next check

**Hardcoded secret found?**
- YES: Remove, rotate secret, commit fix immediately
- NO: Continue to code security checks

**Type safety issues found?**
- HIGH count: Schedule focused cleanup session
- LOW count: Fix as part of next PR

**Multiple high-risk findings?**
- YES: Schedule security review with team
- NO: Document and track in issues

---

## Incident Response (Critical Vuln Found)

1. **Assess impact (5 min)**
   - Is project version affected?
   - Can it be exploited in current usage?
   - What's the CVSS score?

2. **Patch immediately (15 min)**
   - Update dependency
   - Run full test suite
   - Verify fix

3. **Deploy (10 min)**
   - Commit with security flag
   - Merge through the normal review path, expedited
   - Monitor CI/CD

4. **Document (5 min)**
   - Create security advisory entry
   - Log in audit report
   - Notify stakeholders if severe

---

## Tools Configuration

### Secrets baseline
Create the baseline once (`detect-secrets scan > .secrets.baseline`, or a
`.gitleaks.toml` allowlist) to track known, intentional values such as test
credentials, and review every change to it.

### Static scanner
Configure it in the project's usual config file (for example `[tool.bandit]` in
`pyproject.toml`, `.semgrep.yml`, or a `gosec` config). Exclude test fixtures and
vendored code, and do not skip rule categories without a written reason.

### Type checker
Run it in its strictest mode the codebase can sustain, and enforce it in CI.