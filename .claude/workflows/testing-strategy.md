<!-- prompticorn: unit=agent/test layer=builtin version=0.0.0-dev.0 digest=f691fda553d9ff77a847a8d9613818c8e930c5558d0f2f25f821ee4d498ec369 -->
## Purpose

A testing strategy is a set of decisions: which risks to cover, with which kinds of tests, how fast the feedback must be, and who maintains it. This workflow produces a strategy a team can act on, and a method for keeping it healthy.

## When to Use This Workflow

- Starting a new project or service.
- The suite is slow, flaky or still lets bugs through.
- Adopting a new framework, language or architecture.
- Defining a release gate or quality bar.

## Phase 1: Understand risk

1. List the product's main capabilities and the ways each can fail: wrong results, lost data, security exposure, outages, slow responses, broken integrations, poor accessibility.
2. Score each by impact (money, trust, safety, legal) and likelihood (complexity, change frequency, history of defects, new technology).
3. Pull evidence: the defect tracker, incident reviews and support tickets. The areas that broke before will break again.
4. Agree the quality bar with stakeholders: what must never break, and what may be fixed after release.

Output: a ranked risk list, which is the basis for everything below.

## Phase 2: Choose test levels

| Level | Purpose | Speed | Count |
|-------|---------|-------|-------|
| Unit | Logic, branches, edge cases in isolation | milliseconds | many |
| Integration | Real collaboration with a database, queue, filesystem or HTTP client | seconds | moderate |
| Contract | Agreement between a consumer and a provider of an API | seconds | one set per interface |
| End-to-end | Critical journeys through the deployed system | tens of seconds | few |
| Non-functional | Performance, security, accessibility, resilience | varies | targeted |

1. Map each high-risk item to the cheapest level that can detect its failure. Logic bugs belong in unit tests, wiring bugs in integration tests, and "can a customer pay" in an end-to-end test.
2. Choose the shape on purpose. Many systems do well with a pyramid, while a thin service or UI-heavy product may prefer more integration tests (a "trophy"). The guide is feedback speed and confidence per unit of maintenance.
3. Do not duplicate: if a lower level covers a rule, the higher level only needs to confirm the path works.

## Phase 3: Define conventions

1. Use the language's standard test runner and assertion style, so any engineer can contribute. Keep test code in a consistent location and naming pattern.
2. Structure each test as arrange, act, assert, with one behavior per test and a name that says what is expected.
3. Decide a test double policy: use real implementations of your own code, fakes for slow or external services, and stubs or mocks only where interaction itself is the behavior. Over-mocked tests lock in implementation details.
4. Make tests independent: no reliance on order, wall-clock time, randomness without a seed, network access or shared mutable data. Inject clocks and random sources.
5. Document the single command that runs each level, locally and in CI.

## Phase 4: Plan test data and environments

1. Build data with factories or builders that create only what a test needs, with sensible defaults.
2. Isolate: a clean database state per test (transactions, truncation or containers), unique identifiers, and cleanup in teardown.
3. Keep production data out of tests. Use synthetic or anonymized data.
4. Provide an environment for end-to-end and integration tests that can be created on demand, ideally per pull request, with third-party services replaced by sandbox or simulated versions.

## Phase 5: Set gates and metrics

1. Pipeline order: lint and static checks, unit tests, integration tests, then end-to-end after deploy to a test environment. Fail fast at the cheapest step.
2. Require a passing suite before merge. Set a time budget, such as unit tests under a few minutes, and shard or parallelize to hold it.
3. Use coverage on changed lines as a prompt for review, not as a goal. A threshold that is easy to game encourages weak assertions. For critical modules consider mutation testing to check that tests detect faults.
4. Track: suite duration, flake rate, defects found by stage, and defects that escaped to production.

## Phase 6: Keep it healthy

1. Treat a flaky test as a bug. Quarantine it with an owner and a deadline, find the cause (timing, shared state, order, environment), and fix or delete it.
2. After each production defect, add a test that fails on the old code, then fix it.
3. Each quarter, remove tests that duplicate others, test only mocks, or have never failed in a long time, and revisit the risk list.
4. Refactor tests with the same care as production code, since a brittle suite makes change expensive.

## Success Criteria

- The ranked risk list exists and every high-risk item names the tests that cover it.
- Pull request feedback arrives within the agreed time budget.
- Each critical user journey has an end-to-end test, and each escaped defect has a regression test.
- The flake rate is measured and below the agreed limit.
- The suite runs from a clean checkout with the documented command.
- Coverage and mutation results are used to find gaps, not reported as the goal.

## Common Pitfalls

- Treating coverage percentage as quality.
- A suite dominated by slow end-to-end tests that fail for environmental reasons.
- Tests coupled to implementation details, breaking on every refactor.
- Shared test data that makes tests pass or fail depending on order.
- Retrying failed tests automatically and never investigating why.
- Writing tests only for the happy path.
- Leaving test ownership vague so that nobody fixes the red build.

## Related

Pair with performance testing and security testing for the non-functional layers, and with a coverage improvement workflow for closing specific gaps.

## Deliverables

- The ranked risk list and the mapping from each risk to test levels.
- A one-page strategy: levels, tools, conventions, data approach and gates.
- Pipeline configuration with stage order and time budgets.
- A dashboard or report of duration, flake rate and escaped defects.
- A named owner for suite health and a review date.