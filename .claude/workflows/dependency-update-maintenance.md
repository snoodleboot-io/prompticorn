<!-- prompticorn: unit=agent/migration layer=builtin version=0.0.0-dev.0 digest=78fb891b9f663743de5c25a5855bf22daae905ff754638863f999a05ee19102b -->
# Dependency Update Workflow
name: "dependency-update-maintenance"

**Version:** 1.0  
**Cadence:** Weekly (Monday)  
**Owner:** Engineering Team  
**Status:** Active

---

## Quick Reference

Every step below is phrased in terms of the project's own tooling: its
**package manager**, its **manifest** (the file that declares dependencies), its
**lockfile** (the file that pins resolved versions), its **vulnerability
auditor**, and its **test runner**. Run them from the repository root:

```bash
cd "$(git rev-parse --show-toplevel)"
```

Identify the ecosystem from the manifest present at the root, then use the
matching commands. Projects with more than one ecosystem (for example a Python
backend and a TypeScript frontend) run the workflow once per manifest.

| Ecosystem | List outdated | Upgrade + relock | Vulnerability audit | Manifest + lockfile |
|-----------|---------------|------------------|---------------------|---------------------|
| Python (uv) | `uv pip list --outdated` | `uv lock --upgrade && uv sync` | `pip-audit` | `pyproject.toml`, `uv.lock` |
| Python (pip) | `pip list --outdated` | `pip install -U -r requirements.in` + `pip-compile` | `pip-audit` | `requirements.in`, `requirements.txt` |
| Node (npm) | `npm outdated` | `npm update` | `npm audit` | `package.json`, `package-lock.json` |
| Node (pnpm) | `pnpm outdated` | `pnpm update` | `pnpm audit` | `package.json`, `pnpm-lock.yaml` |
| Go | `go list -m -u all` | `go get -u ./... && go mod tidy` | `govulncheck ./...` | `go.mod`, `go.sum` |
| Rust | `cargo outdated` | `cargo update` | `cargo audit` | `Cargo.toml`, `Cargo.lock` |
| Java (Maven) | `mvn versions:display-dependency-updates` | `mvn versions:use-latest-releases` | OWASP `dependency-check` | `pom.xml` |
| .NET | `dotnet list package --outdated` | `dotnet add package <name>` per package | `dotnet list package --vulnerable` | `*.csproj`, `packages.lock.json` |

### Weekly Dependency Check
1. List outdated dependencies with the package manager.
2. Separate major version bumps (possible breaking changes) from minor and patch.

### Monthly Security Audit
Run the ecosystem's vulnerability auditor and triage every finding.

### Update Command
1. Upgrade dependencies and regenerate the lockfile.
2. Run the full test suite, with coverage if the project measures it.
3. If tests pass, commit the manifest and lockfile together:

```bash
git add <manifest> <lockfile>
git commit -m "chore(deps): update dependencies"
```

---

## Monthly Scheduled Update (First Monday of Month)

**Timeline:** 2 hours

1. **Check outdated packages** (5 min)
   - List outdated dependencies with the package manager
   - Identify major vs minor updates
   - Flag breaking changes (major version bumps)

2. **Update dependencies** (10 min)
   - Upgrade and regenerate the lockfile
   - Review the lockfile diff for unexpected transitive changes

3. **Run test suite** (20 min)
   - Run the full suite with the project's test runner, with coverage if measured
   - If failures: investigate, may need code changes
   - Check coverage hasn't dropped

4. **Security audit** (5 min)
   - Run the vulnerability auditor
   - Flag any CVEs in dependencies

5. **Commit and document** (10 min)
   - Commit: `git commit -m "chore(deps): monthly dependency update"`
   - Record a summary wherever the team logs maintenance
   - Log: # of packages updated, vulnerabilities fixed

6. **Verify in CI** (5 min)
   - Push the branch and open a pull request
   - Wait for CI to pass
   - Confirm all checks green

---

## Weekly Security Check (Every Wednesday)

**Timeline:** 15 minutes

Run the vulnerability auditor with descriptions enabled. If vulnerabilities are
found:

1. Update the vulnerable package (or pin a patched version)
2. Rerun tests
3. Commit immediately
4. Alert the team if critical

---

## Decision Tree

**Does update have breaking changes?**
- NO: Apply it immediately
- YES: Create PR for review, test thoroughly

**Do tests fail after update?**
- NO: Proceed to CI verification
- YES: Investigate, may need code changes or dependency constraint

**Are new vulnerabilities detected?**
- NO: Continue normal workflow
- YES: Prioritize patching (P0 if critical, P1 if high)

---

## Rollback Procedure

If an update breaks something:

```bash
# Restore the previous manifest and lockfile
git checkout HEAD~1 -- <manifest> <lockfile>
```

Then reinstall from the restored lockfile with the package manager (for example
`uv sync`, `npm ci`, `cargo build`), confirm the test suite passes, and commit
the rollback with an explanation:

```bash
git commit -m "chore(deps): revert update to X due to breaking changes

- Specific issue encountered
- Need to evaluate alternative approach"
```

---

## Troubleshooting

**Issue:** Tests fail after update
- Check git diff for actual code changes needed
- Some updates require code migration (e.g., API changes)
- Revert and check changelog if issue unclear

**Issue:** Security tool shows CVE but package says resolved
- Verify CVE date vs package release date
- May be false positive or tool lag
- Check the upstream security advisory

**Issue:** Update blocked by version conflict
- Inspect the dependency tree (`uv tree`, `npm ls <package>`, `go mod graph`,
  `cargo tree`, `mvn dependency:tree`)
- May need to constrain version of other package
- Document constraint and reason in code comment