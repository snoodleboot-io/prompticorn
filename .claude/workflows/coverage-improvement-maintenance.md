<!-- prompticorn: unit=agent/test layer=builtin version=0.0.0-dev.0 digest=3074fbfb06fcea127a8fe39527b74297103378cd41ec1babc66662689185b155 -->
# Test Coverage Improvement Workflow
name: "coverage-improvement-maintenance"

**Version:** 1.0  
**Cadence:** Weekly (Friday) + Quarterly Deep-Dive  
**Owner:** QA Team / Engineering  
**Status:** Active

---

## Quick Reference

Every step is phrased in terms of the project's own **test runner** and
**coverage tool**. Run them from the repository root:

```bash
cd "$(git rev-parse --show-toplevel)"
```

| Ecosystem | Coverage report with missing lines | HTML report location |
|-----------|------------------------------------|----------------------|
| Python (pytest-cov) | `pytest --cov=<package> --cov-report=term-missing --cov-report=html` | `htmlcov/index.html` |
| JavaScript/TypeScript (Jest) | `jest --coverage` | `coverage/lcov-report/index.html` |
| JavaScript/TypeScript (Vitest) | `vitest run --coverage` | `coverage/index.html` |
| Go | `go test -coverprofile=coverage.out ./... && go tool cover -func=coverage.out` | `go tool cover -html=coverage.out` |
| Rust | `cargo llvm-cov --html` (or `cargo tarpaulin --out Html`) | `target/llvm-cov/html/index.html` |
| Java (JaCoCo) | `mvn test jacoco:report` | `target/site/jacoco/index.html` |
| .NET (coverlet) | `dotnet test --collect:"XPlat Code Coverage"` + `reportgenerator` | the `reportgenerator` target directory |

### Weekly Coverage Check (20 min)
1. Generate the coverage report, including per-file missing lines.
2. Open the HTML report to see uncovered lines and branches in context.
3. Sort modules by coverage and note the lowest ones.

---

## Record the Baseline

Before improving coverage, write down where it stands so progress is measurable:

```markdown
**Overall:** X% (covered lines / total lines)
**Target:** [team target, e.g. 85% overall, 90% for critical modules]

**Lowest Coverage (Priority 1):**
- `path/to/module_a` - X% (N lines)
- `path/to/module_b` - X% (N lines)
```

---

## Weekly Coverage Report

**Template:**
```markdown
# Coverage Report - Week of YYYY-MM-DD

## Overall Metrics
- Overall coverage: X% (target: Y%)
- Trend: [Up/Down/Stable]
- New coverage added: X%

## Top Improvements This Week
- Module A: +5% (was 60%, now 65%)
- Module B: +3% (was 42%, now 45%)

## Lowest Coverage (Action Needed)
- Module X: 20% (currently untested)
- Module Y: 35% (basic coverage only)

## New Tests Added
- X unit tests
- X integration tests
- X edge case tests

## Coverage Targets Met
- [ ] Target for core modules (critical paths)
- [ ] Target for most modules
- [ ] Overall minimum

## Blockers
[Any issues preventing coverage increase]
```

---

## Quarterly Deep-Dive (4 hours)

### Phase 1: Analyze Gaps (1 hour)

1. Generate the detailed HTML report with the coverage tool.
2. Export the per-file missing-lines report to a file for analysis.
3. In the HTML report, identify:
   - Untested functions
   - Untested error paths
   - Edge cases not covered
   - Integration gaps

**What to look for:**
- Missing tests for error conditions
- Edge cases not covered
- Integration between modules
- Async/parallel code paths
- Database transaction handling

### Phase 2: Plan Tests (1.5 hours)

For each low-coverage module:
1. Identify untested functions
2. Categorize: happy path, error path, edge case
3. Estimate effort (XS/S/M)
4. Prioritize by risk (critical path first)

**Template:**
```
Module: [name]
Current coverage: X%
Target: Y%
Gap: X lines to cover

Functions needing tests:
- function_a(): Y lines (happy path) - XS
- function_b(): Z lines (error handling) - S
- function_c(): W lines (edge cases) - M

Total effort: X days
Priority: [P0/P1/P2]
```

### Phase 3: Implement Tests (1.5 hours + ongoing)

Follow the project's test conventions: its test directory layout, file naming
(`test_*.py`, `*.test.ts`, `*_test.go`, ...), and Arrange-Act-Assert structure.
One test per behaviour, named for the scenario it covers.

### Phase 4: Verify (30 min)

Run only the new tests with coverage scoped to the module under test, and
confirm the lines you targeted are no longer reported as missing.

---

## Monthly Coverage Target Tracking

| Month | Target | Actual | Status | Focus Area |
|-------|--------|--------|--------|-----------|
| Month 1 | baseline + 5% | - | | Critical files |
| Month 2 | baseline + 10% | - | | Lowest-coverage modules |
| Month 3 | team target | - | | Integration tests, error paths |

---

## Decision Tree

**Coverage increased this week?**
- YES: Celebrate! Continue same pace
- NO: Investigate blockers, increase effort

**Any module dropped in coverage?**
- YES: Identify why, revert if accidental
- NO: Good, coverage stable or growing

**Critical module below 50%?**
- YES: P0 priority, block releases
- NO: Normal maintenance

**Coverage below the team target overall?**
- YES: Make test expansion a priority
- NO: Maintain current pace

---

## Tools

### Mutation Testing (verify test quality)

Coverage shows a line ran, not that a test would catch it breaking. Mutation
testing checks the latter.

| Ecosystem | Tool |
|-----------|------|
| Python | `mutmut`, `cosmic-ray` |
| JavaScript/TypeScript | Stryker (`npx stryker run`) |
| Java | PIT (`mvn org.pitest:pitest-maven:mutationCoverage`) |
| Rust | `cargo mutants` |
| Go | `go-mutesting` |
| .NET | Stryker.NET (`dotnet stryker`) |

---

## Setting Coverage Thresholds

Enforce the minimum in configuration so CI fails when coverage regresses:

| Ecosystem | Where the threshold lives |
|-----------|---------------------------|
| Python (coverage.py) | `[tool.coverage.report] fail_under = 85` in `pyproject.toml` |
| Jest | `coverageThreshold: { global: { lines: 85, branches: 80 } }` in `jest.config` |
| Vitest | `test.coverage.thresholds` in `vitest.config` |
| Java (JaCoCo) | a `check` execution with `<minimum>` rules in `pom.xml` |
| Go | a CI step comparing `go tool cover -func` total against the target |

Exclude only code that genuinely cannot be tested (platform guards, abstract
stubs), and keep the exclusion list short and commented.

---

## Coverage Improvement Action Plan

**Week 1: Critical Files**
- The lowest-coverage modules on the critical path, raised to the target

**Week 2: Important Modules**
- Remaining modules below target, ordered by risk

**Week 3: Integration & Edge Cases**
- Add integration tests
- Edge case coverage
- Error path coverage
- Final verification against the baseline

**Result:** Overall coverage from baseline to the team target.