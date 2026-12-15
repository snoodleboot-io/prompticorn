---
name: "performance-testing"
description: Conduct performance testing
---

## Purpose

Find out, before users do, how the system behaves under load and where it breaks, and turn the answer into a repeatable check.

## Steps

1. **Define goals as numbers.** Pick the user journeys that matter and set targets: latency percentiles (p95, p99), throughput, error rate and resource ceilings.
2. **Model the workload.** Use production traffic data for the mix of requests, think time, concurrency and data volume. Prepare realistic test data.
3. **Prepare the environment.** Use one that matches production in size, configuration and data shape, isolated from other traffic. Note every difference.
4. **Choose the test types.** Smoke (one user), load (expected peak), stress (beyond peak until failure), spike (sudden jump) and soak (hours at normal load for leaks).
5. **Instrument.** Collect application metrics, database and queue metrics, and host resources during every run, with the run id attached.
6. **Run, one variable at a time.** Warm up first, hold a steady state, record the results and compare with the baseline.
7. **Analyze and report.** Find the first saturated resource, fix it, and re-run. Save results with the version tested.
8. **Automate a small version** in CI as a regression gate.

## Success Criteria

- Targets exist as numbers and each run reports pass or fail against them.
- Load shape matches measured production traffic, not a guess.
- The breaking point and the first bottleneck are known.
- Results are reproducible and stored with commit, environment and configuration.
- A regression check runs automatically.

## Pitfalls

- Averages instead of percentiles, hiding tail latency.
- A load generator that is the bottleneck, or that sits on a different network than real users.
- Testing with a tiny dataset or hot cache, so the database never works.
- Coordinated omission: the tool slows down when the system does and under-reports latency.
- Running against a shared environment where other work distorts results.
