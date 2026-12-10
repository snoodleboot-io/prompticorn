# Coverage Improvement Workflow
name: "coverage-improvement-maintenance"

**Version:** 1.0

### Weekly Coverage Check (20 min)

Run from the repository root (`cd "$(git rev-parse --show-toplevel)"`) with the
project's own test runner and coverage tool:

| Ecosystem | Coverage report with missing lines |
|-----------|------------------------------------|
| Python (pytest-cov) | `pytest --cov=<package> --cov-report=term-missing --cov-report=html` |
| JavaScript/TypeScript (Jest) | `jest --coverage` |
| JavaScript/TypeScript (Vitest) | `vitest run --coverage` |
| Go | `go test -coverprofile=coverage.out ./... && go tool cover -func=coverage.out` |
| Rust | `cargo llvm-cov --html` (or `cargo tarpaulin`) |
| Java (JaCoCo) | `mvn test jacoco:report` |
| .NET (coverlet) | `dotnet test --collect:"XPlat Code Coverage"` |

1. Generate the report, including per-file missing lines.
2. Open the HTML report to see uncovered branches in context.
3. List the lowest-coverage modules and pick the riskiest to improve first.
