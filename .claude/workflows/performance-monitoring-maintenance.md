<!-- prompticorn: unit=agent/performance layer=builtin version=0.0.0-dev.0 digest=5e66f5da83e58e0d0eb3171251d0d4f6aaccde4af85cd2c010a53f605a1ff1b6 -->
# Performance Monitoring Workflow
name: "performance-monitoring-maintenance"

**Version:** 1.0  
**Cadence:** Weekly (Thursday) + On-demand  
**Owner:** Engineering Team  
**Status:** Active

---

## Quick Reference

Every step below is phrased in terms of the project's own tooling: its **test
runner**, **build tool**, **benchmark harness** and a **complexity analyser**.
Run them from the repository root:

```bash
cd "$(git rev-parse --show-toplevel)"
```

| Ecosystem | Time the suite | Slowest tests | Run tests in parallel | Benchmarks |
|-----------|----------------|---------------|-----------------------|------------|
| Python | `time pytest -q` | `pytest --durations=10` | `pytest -n auto` (pytest-xdist) | `pytest-benchmark` |
| JavaScript/TypeScript | `time npm test` | Jest/Vitest per-test timings (`--verbose`) | on by default (`--maxWorkers`) | `vitest bench`, `tinybench` |
| Go | `time go test ./...` | `go test -json ./...` (per-test `Elapsed`) | `t.Parallel()`, `-p N` | `go test -bench=. -benchmem` |
| Rust | `time cargo test` | `cargo nextest run` (flags slow tests) | on by default | `cargo bench` (criterion) |
| Java (Maven) | `time mvn test` | Surefire reports (per-test time) | Surefire `parallel` / `forkCount` | JMH |
| .NET | `time dotnet test` | `dotnet test --logger "console;verbosity=detailed"` | xUnit/NUnit parallelization | BenchmarkDotNet |

| Ecosystem | Complexity | Maintainability |
|-----------|------------|-----------------|
| Any | `lizard <src>` (cyclomatic complexity and function length) | SonarQube / Code Climate rating |
| Python | `radon cc <src> -a` | `radon mi <src>` |
| JavaScript/TypeScript | ESLint `complexity` rule | `eslint-plugin-sonarjs` |
| Go | `gocyclo -avg .` | `gocognit .` |
| Java | PMD `CyclomaticComplexity` | PMD / SonarQube |

### Weekly Performance Check (30 min)
1. Time the full test suite and list the slowest tests.
2. Measure average and maximum complexity for the source tree.
3. Check maintainability for the modules that changed most.
4. Record the size of the build artifact or bundle (`du -sh` on the build
   output, or the bundler's size report).

---

## Metrics to Monitor

### Test Suite Performance
**Target:** a team-agreed budget for the full suite (record the baseline first)

Time the full suite with the test runner.

**What to do if slow:**
- If well over budget: Investigate slow tests
- List the slowest tests with the test runner's timing report
- Run tests in parallel if the runner supports it
- Move slow integration tests to separate CI job

### Code Complexity
**Target:** Average cyclomatic complexity < 5

Measure with `lizard <src>` or the ecosystem's analyser.

**Interpretation:**
- 1-5: Simple, clear
- 6-10: Moderate, watch this
- 11-20: High complexity, consider refactoring
- 21+: Very high, refactor required

**Action:**
- If avg complexity > 5: Schedule refactoring
- Focus on functions above 10
- Extract helper functions

### Maintainability Index
**Target:** the tool's top band (for example radon rank `A`, SonarQube `A`)

**Action:**
- If a module drops a band: Not urgent but monitor
- If a module reaches the bottom band: Schedule improvement work
- Focus on files with lowest scores

### Code Size Metrics
**Monitor these quarterly:**
- Total lines of code (`cloc <src>` or `tokei`)
- Number of functions/classes
- Average function length (target: < 30 lines; `lizard` reports it)

---

## Weekly Performance Report

**Template:**
```markdown
# Weekly Performance Report
**Week of:** YYYY-MM-DD

## Test Suite
- Duration: X seconds
- Pass rate: X%
- Coverage: X%
- Status: ✅ / ⚠️

## Code Quality
- Avg complexity: X
- Maintainability: X
- New issues: X
- Status: ✅ / ⚠️

## Build/Deploy
- CI duration: X min
- Deploy duration: X min
- Artifact / bundle size: X
- Failures: X
- Status: ✅ / ⚠️

## Alerts
[Any performance regressions]

## Actions This Week
- [Action 1]
- [Action 2]
```

---

## Decision Tree

**Test suite slower than last week?**
- YES: List the slowest tests, identify what changed
- NO: Continue to next metric

**Code complexity increasing?**
- YES: Review recent commits, refactor high-complexity functions
- NO: Acceptable

**CI/CD slower than last week?**
- YES: Check resource usage, enable caching if not present
- NO: Acceptable

**Coverage trending down?**
- YES: Block new PRs without tests, increase focus
- NO: Maintain current pace

---

## Optimization Opportunities

### If the Test Suite Is Over Budget
1. Identify the slowest tests with the runner's timing report
2. Check if they use real I/O or test doubles
3. Run tests in parallel (see the Quick Reference table)
4. Share expensive setup through fixtures / setup hooks
5. Consider splitting into unit/integration/slow

### If Complexity Rising
1. Extract helper functions
2. Break down large conditionals
3. Use early returns to reduce nesting
4. Consider breaking class into smaller classes
5. Document complex algorithms

### If Maintainability Declining
1. Improve variable/function naming
2. Remove commented-out code
3. Reduce function length (target < 30 lines)
4. Extract duplicated code
5. Document unclear functions

---

## Historical Trends (Monthly Review)

Track over time:
- Test duration trend
- Complexity trend
- Coverage trend
- Lines of code growth
- Dependency count
- Artifact / bundle size

**Maintenance log entry:**
```
PERFORMANCE - WEEK OF YYYY-MM-DD
- Test suite: X sec (was Y, trend: up/down/stable)
- Avg complexity: X.X (was Y.Y, trend: up/down/stable)  
- Coverage: X% (was Y%, trend: up/down/stable)
- Actions: [list any changes made]
```

---

## Tools Setup

Install the analysers as development dependencies with the project's package
manager, or run them from CI, so every contributor gets the same versions:

- **Complexity:** `lizard` works across most languages; use the ecosystem's
  analyser where the team already has one (see the table above).
- **Test timing and parallelism:** usually built into the test runner or a
  plugin for it (see the table above).
- **Benchmarks:** the ecosystem's benchmark harness, run on a quiet machine and
  compared against a stored baseline.

---

## Red Flags

- Test suite duration increasing week-over-week
- Complexity growing in critical modules
- Coverage trending down consistently
- More failures in CI than locally
- Memory usage growing significantly
- Build time increasing consistently

**Response:** Schedule team discussion about root cause, create improvement task