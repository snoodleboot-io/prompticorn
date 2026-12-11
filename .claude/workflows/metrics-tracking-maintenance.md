<!-- prompticorn: unit=agent/observability layer=builtin version=0.0.0-dev.0 digest=a65796110c5b913f5f2154cb2037071b99ae2a8fc5fb46d780bbcfb7582767ed -->
# Metrics & Monitoring Workflow
name: "metrics-tracking-maintenance"

**Version:** 1.0  
**Cadence:** Weekly (Monday) + Monthly Trend Analysis  
**Owner:** Engineering Team / Product Manager  
**Status:** Active

---

## Quick Reference

Every metric below is collected with the project's own tooling: its **test
runner**, **coverage tool**, **linter** and **package manager**. Run them from
the repository root:

```bash
cd "$(git rev-parse --show-toplevel)"
```

| Ecosystem | Coverage (machine-readable) | List tests | Outdated dependencies |
|-----------|-----------------------------|------------|-----------------------|
| Python | `pytest --cov=<package> --cov-report=json` (`coverage.json`) | `pytest --collect-only -q` | `pip list --outdated` |
| JavaScript/TypeScript | `jest --coverage --coverageReporters=json-summary` (`coverage/coverage-summary.json`) | `jest --json --outputFile=jest.json` (`numTotalTests`) | `npm outdated` |
| Go | `go test -coverprofile=coverage.out ./...` + `go tool cover -func=coverage.out` | `go test -list . ./...` | `go list -m -u all` |
| Rust | `cargo llvm-cov --summary-only` | `cargo test -- --list` | `cargo outdated` |
| Java (Maven) | `mvn test jacoco:report` (`target/site/jacoco/jacoco.csv`) | Surefire reports | `mvn versions:display-dependency-updates` |
| .NET | `dotnet test --collect:"XPlat Code Coverage"` | `dotnet test --list-tests` | `dotnet list package --outdated` |

Language-neutral tools cover the rest:
- **Lines of code:** `cloc <src>` or `tokei`
- **Cyclomatic complexity:** `lizard <src>` (average and maximum per function),
  or the ecosystem's own (`radon cc`, `gocyclo`, ESLint's `complexity` rule,
  PMD)

### Weekly Metrics Collection (30 min)
1. Run the test suite with coverage; record coverage %, test count and pass rate.
2. Record lines of code for source and tests.
3. Record average and maximum complexity for the source tree.
4. Record the number of outdated dependencies and open vulnerabilities.
5. Append one dated row to `metrics-log.csv` (see Dashboard below).

---

## Key Metrics to Track

### Code Metrics

| Metric | Target | Why | Source |
|--------|--------|-----|--------|
| **Coverage** | Team target (85% is common) | Ensures quality | Coverage tool |
| **Test Count** | Growing | More tests = fewer bugs | Test runner |
| **Lines of Code** | Track the trend | Growth without tests is risk | `cloc` / `tokei` |
| **Avg Complexity** | < 5 | Maintainability | `lizard` or ecosystem tool |
| **Cyclomatic Max** | < 15 | No overly complex functions | `lizard` or ecosystem tool |

### Quality Metrics

| Metric | Target | Why | Source |
|--------|--------|-----|--------|
| **Type Errors** | 0 | Type safety | Type checker / compiler |
| **Lint Issues** | 0 | Clean code | Linter |
| **Test Pass Rate** | 98%+ | Reliability | Test runner |
| **Dependency Versions** | Current | Security | Package manager's outdated list |

### Operational Metrics

| Metric | Target | Why | Source |
|--------|--------|-----|--------|
| **Build Time** | < 5 min | Fast feedback | CI run duration |
| **Release Frequency** | Team cadence | Regular updates | Git tags |
| **Issue Response** | < 24h | User support | Issue tracker |
| **PR Review Time** | < 48h | Fast iteration | Code host PR data |

---

## Weekly Metrics Report

**Template (save as `metrics-YYYY-MM-DD.md`):**

```markdown
# Weekly Metrics Report - Week of YYYY-MM-DD

**Collected:** [Date]  
**Period:** [Start Date] - [End Date]

## Code Quality

### Coverage
- Current: X%
- Target: Y%
- Trend: [↑/→/↓] [+1% / Stable / -2%]
- Last week: Z%

### Tests
- Total: X tests
- Passing: X (Y%)
- Failing: X
- Skipped: X
- Trend: [↑/→/↓] [+10 / Stable / -5]

### Complexity
- Average: X (target: < 5)
- Max: Y (target: < 15)
- Trend: [Improving / Stable / Worsening]

### Type Safety
- Type errors: X
- Suppressions (ignore / nolint / allow comments): X

## Code Volume

### Lines of Code
- Source: X LOC
- Tests: Y LOC
- Docs: Z LOC
- Trend: [+100 / Stable / -50]

### File Count
- Source files: X
- Test files: Y
- Trend: [+2 / Stable / -1]

## Dependencies

### Outdated Packages
- Count: X (target: 0)
- Include: [package names]
- Action: [None / Schedule update / Update immediately]

### Security Issues
- Vulnerabilities: X (target: 0)
- Critical: X
- High: X
- Medium: X

## Performance

### Build/Test Time
- Full test suite: X sec
- Unit tests only: X sec
- Trend: [Faster / Stable / Slower]

### CI/CD
- Build success rate: X% (target: 100%)
- Average build time: X min
- Trend: [Improving / Stable / Declining]

## Team Metrics

### Contributions
- PRs merged this week: X
- Issues closed: X
- Code reviews: X
- Documentation added: X pages

### Responsiveness
- Avg PR review time: X hours (target: < 24h)
- Avg issue response time: X hours (target: < 6h)
- Trend: [Improving / Stable / Declining]

## Status

✅ **All metrics in target range**  
⚠️ **[X] metrics need attention**  
🔴 **[X] metrics critical**

## Alerts

[Any metrics that need immediate action]

## Notes

[Unusual trends, blockers, or observations]

## Next Week Focus

- [Focus area 1]
- [Focus area 2]
```

---

## Monthly Trend Analysis (1.5 hours)

### Step 1: Collect Weekly Reports (15 min)
Gather all 4-5 weekly reports for the month, or the month's rows from
`metrics-log.csv`.

### Step 2: Analyze Trends (45 min)
Load `metrics-log.csv` into a spreadsheet or notebook and, for each metric,
compare the latest value with the previous week and with the start of the month.
Mark each as improving (↑), stable (→) or declining (↓) relative to its target.

### Step 3: Create Monthly Summary (30 min)

```markdown
# Monthly Metrics Summary - [Month YYYY]

## Overall Assessment
[1-2 sentences on how month went]

## Metrics Trend

### Coverage
- Week 1: X%
- Week 2: X%
- Week 3: X%
- Week 4: X%
- Trend: [↑ Improving / → Stable / ↓ Declining]
- Target: Y% (gap: Z%)

### Tests
- Week 1: N tests
- Week 2: N tests
- Week 3: N tests
- Week 4: N tests
- Trend: [↑ / → / ↓]

### Complexity
- Week 1: X avg
- Week 2: X avg
- Week 3: X avg
- Week 4: X avg
- Trend: [↑ / → / ↓]

## Best Performers
- [Team/Area with best metrics]
- [Area with most improvement]

## Areas Needing Attention
- [Coverage still below target]
- [Complexity in [module]]
- [Build time trending up]

## Recommendations

### Immediate (This Week)
- [Action 1]
- [Action 2]

### This Month
- [Action 1]
- [Action 2]

### This Quarter
- [Strategic improvement]

## Confidence Level
- Code quality: [High / Medium / Low]
- Test coverage: [High / Medium / Low]
- Performance: [High / Medium / Low]
- Release readiness: [High / Medium / Low]
```

---

## Dashboard (Optional - Manual Tracking)

**Create a simple tracking sheet (CSV or shared spreadsheet):**

```
Date,Coverage%,Tests,TestPass%,AvgComplexity,BuildTime(sec),Issues,PRs,Notes
YYYY-MM-DD,X,N,X,X,N,N,N,"baseline"
YYYY-MM-DD,X,N,X,X,N,N,N,"[what changed this week]"
```

**Update weekly, review monthly for trends**

---

## Decision Tree

**Metrics improving?**
- YES: Celebrate! Maintain pace
- NO: Investigate what changed

**Coverage below target?**
- YES: Make test expansion priority
- NO: Maintain, continue

**Build time increasing?**
- YES: Investigate (slow tests, dependencies?)
- NO: Good, stable

**Security vulnerabilities?**
- YES: P0 priority
- NO: Continue normal workflow

**Test pass rate < 95%?**
- YES: Debug failures, fix issues
- NO: Acceptable

---

## Tracking Tools

### Manual Tracking
- CSV file (`metrics-log.csv`)
- Shared spreadsheet (team dashboard)
- Markdown reports (in git)

### Automated Tools (Optional)
- A scheduled CI job that runs the collection steps and commits or uploads the
  results
- The coverage tool's JSON/XML output, fed to a coverage service or dashboard
- The test runner's timing report (slowest tests) for build-time trends

### Integration Points
- Commit: Include metrics in commit message for major changes
- PR: Add metrics comparison in PR description
- Release: Include metrics in release notes