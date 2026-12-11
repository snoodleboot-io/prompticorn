# Metrics Tracking Workflow
name: "metrics-tracking-maintenance"

**Version:** 1.0

### Weekly Metrics Collection (30 min)

Run from the repository root (`cd "$(git rev-parse --show-toplevel)"`) with the
project's own test runner, coverage tool and package manager:

| Ecosystem | Coverage (machine-readable) | List tests | Outdated dependencies |
|-----------|-----------------------------|------------|-----------------------|
| Python | `pytest --cov=<package> --cov-report=json` | `pytest --collect-only -q` | `pip list --outdated` |
| JavaScript/TypeScript | `jest --coverage --coverageReporters=json-summary` | `jest --json --outputFile=jest.json` (`numTotalTests`) | `npm outdated` |
| Go | `go test -coverprofile=coverage.out ./...` + `go tool cover -func=coverage.out` | `go test -list . ./...` | `go list -m -u all` |
| Rust | `cargo llvm-cov --summary-only` | `cargo test -- --list` | `cargo outdated` |
| Java (Maven) | `mvn test jacoco:report` | Surefire reports | `mvn versions:display-dependency-updates` |

Language-neutral: `cloc <src>` or `tokei` for lines of code, `lizard <src>` for
average and maximum cyclomatic complexity.

1. Record coverage, test count and pass rate.
2. Record lines of code and average / maximum complexity for the source tree.
3. Record the number of outdated dependencies.
4. Append one dated row to `metrics-log.csv` and compare with last week.
