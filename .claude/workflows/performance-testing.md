<!-- prompticorn: unit=agent/qa-tester layer=builtin version=0.0.0-dev.0 digest=66fd8e3aea7008288a0b9405f711e636555b9740e9fd1034a4e7ab4b68f81d0a -->
## Purpose

Performance testing answers four questions with evidence: does the system meet its targets at expected load, how does it behave beyond that, what limits it first, and has anything gotten worse since last release. This workflow covers planning, executing and acting on the answers.

## When to Use This Workflow

- Before launching a feature, campaign or migration that changes traffic.
- Setting up capacity planning or autoscaling limits.
- A regression is suspected after a release or dependency upgrade.
- Establishing an automated performance gate.

## Phase 1: Set objectives

1. Name the user journeys and API operations to test: the ones that earn money, that are most frequent and that are most expensive.
2. For each, state a target a stakeholder agreed to.
   - Latency: p50, p95 and p99 under a stated load.
   - Throughput: requests or transactions per second at peak.
   - Errors: a maximum error rate.
   - Resources: CPU, memory, connection and queue limits you will not exceed.
3. If no targets exist, derive them from the service level objective or measure the current behavior and agree to "no worse than" as the first target.

## Phase 2: Model the workload

1. Pull production data: requests per second by endpoint, the daily peak, the ratio of reads to writes, payload sizes, session length and user behavior.
2. Convert it into a scenario: the mix of journeys, think time between steps, ramp-up shape and number of concurrent users or arrival rate. Prefer an arrival-rate (open) model for public services, since real users do not wait for each other.
3. Build test data that matches production in volume, distribution and uniqueness. Parameterize identifiers so requests do not all hit one cached record. Do not use real personal data.
4. Apply growth: test the expected peak, then the peak plus the growth you plan to support (often 2x).

## Phase 3: Prepare the environment

1. Use an environment sized like production, or scale results deliberately and say so. Match instance types, database size and indexes, network topology, caches and feature flags.
2. Isolate it from other traffic and from background jobs not present in production, and stub third-party services that you must not load, while modeling their latency.
3. Run the load generator on separate machines, close to the system, with enough capacity. Check it is not saturated by watching its own CPU and network.
4. Confirm that monitoring works before the first run.

## Phase 4: Choose and run test types

| Test | Shape | Question answered |
|------|-------|-------------------|
| Smoke | One or a few users | Does the script and system work at all |
| Load | Expected peak for 15 to 60 minutes | Do we meet targets at normal peak |
| Stress | Ramp past peak until failure | Where and how does it break, and does it recover |
| Spike | Sudden large jump | Does autoscaling and queuing cope |
| Soak | Normal load for hours | Memory leaks, connection exhaustion, slow degradation |

For every run:
1. Warm up caches, connection pools and any just-in-time compilation before measuring.
2. Hold a steady state long enough to see a stable result.
3. Change one thing between runs, such as a configuration value, an index or a version.
4. Record the run id, commit, configuration and environment with the results.

## Phase 5: Observe

1. Capture client-side metrics: latency percentiles, throughput and error counts by status and endpoint.
2. Capture server-side metrics: CPU, memory, garbage collection or pause time, thread and connection pool use, database query time and locks, queue depth, cache hit rate.
3. Correlate the moment latency rises with the resource that saturates first. That is the bottleneck, and fixing a later one gains nothing.
4. Use tracing or a profiler for the slow path once you know which component to look at.

## Phase 6: Analyze and act

1. Compare with targets and with the previous baseline. Report percentiles and error rate, not averages.
2. Look at the shape: a flat line then a cliff means a hard limit such as a pool size, a linear rise means saturation, and growth over time means a leak.
3. Check test validity: did the generator keep its rate, were errors real, was the data realistic.
4. Fix the first bottleneck, then re-run the same test. Repeat until targets are met or the remaining gap is accepted.
5. Convert findings into capacity numbers: the load one instance handles within target, and the headroom needed.

## Phase 7: Automate and keep

1. Create a short, deterministic performance test for CI or a nightly job that guards the most important endpoints, with thresholds that fail the build.
2. Run the full suite before major releases and when infrastructure changes.
3. Store results in a time series so trends are visible and regressions can be bisected to a commit.
4. Revisit the workload model when production traffic shifts.

## Success Criteria

- Each target is a number with a pass or fail result in the report.
- The workload model is traceable to production data.
- The breaking point, the first bottleneck and the recovery behavior are documented.
- Results are reproducible: same commit and configuration give results within an agreed variance.
- An automated regression test exists and has been proven to fail on a deliberate slowdown.

## Common Pitfalls

- Reporting mean latency, which hides the slowest requests where users suffer.
- Coordinated omission: closed-loop tools wait on slow responses and so under-sample the worst moments.
- A test dataset so small that everything is cached, or so uniform that one row is hit constantly.
- Load generator saturation, giving a ceiling that belongs to the tool.
- Testing a scaled-down environment and extrapolating linearly.
- Treating one green run as proof. Variance exists, so repeat.
- Skipping the soak test, then finding the leak in production on day three.

## Related

Pair with a monitoring workflow for the dashboards used in runs, and with frontend performance for client-side measurement.

## Deliverables

- The objectives table with targets and pass or fail results.
- The workload model and its production data sources.
- Run reports with commit, configuration, environment and graphs.
- A bottleneck analysis, listing what was fixed and what was accepted.
- The CI regression test and the threshold values it enforces.