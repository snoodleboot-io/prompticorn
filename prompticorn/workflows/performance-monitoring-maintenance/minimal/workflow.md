# Performance Monitoring Workflow
name: "performance-monitoring-maintenance"

**Version:** 1.0

### Weekly Performance Check (30 min)

Run from the repository root (`cd "$(git rev-parse --show-toplevel)"`) with the
project's own test runner and build tool:

| Ecosystem | Time the suite | Slowest tests | Benchmarks |
|-----------|----------------|---------------|------------|
| Python | `time pytest -q` | `pytest --durations=10` | `pytest-benchmark` |
| JavaScript/TypeScript | `time npm test` | Jest/Vitest per-test timings (`--verbose`) | `vitest bench` |
| Go | `time go test ./...` | `go test -json ./...` (per-test `Elapsed`) | `go test -bench=. -benchmem` |
| Rust | `time cargo test` | `cargo nextest run` (flags slow tests) | `cargo bench` |
| Java (Maven) | `time mvn test` | Surefire reports | JMH |

1. Time the full test suite and note the slowest tests.
2. Measure complexity with `lizard <src>` (or the ecosystem's tool).
3. Record the size of the build artifact or bundle.
4. Compare each number with last week.
