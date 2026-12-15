<!-- prompticorn: unit=agent/test layer=builtin version=0.0.0-dev.0 digest=823350615ce3df13cc44d39c293e41b27818e65f5711eb5c88fbf3068eb32ce4 -->
## Purpose

A test suite is useful only if it fails when behavior breaks, passes when it does not, and runs often enough to matter. This workflow builds or repairs a suite with that standard, in any language.

## When to Use This Workflow

- Starting tests on an untested codebase
- Restructuring a slow, flaky, or brittle suite
- Setting up CI test gates for a new project
- Defining the testing approach for a new service

## Step 1: Assess risk and current state

1. Run what exists. Record pass rate, run time, and any tests that are skipped or disabled.
2. Identify what is expensive to get wrong: payment or data-loss paths, security checks, core business rules, data migrations.
3. Look at recent production bugs. Each one should map to a missing test.
4. Produce a short prioritized list of areas to cover first.

## Step 2: Choose the test mix

| Layer | Purpose | Typical share |
|-------|---------|---------------|
| Unit | Logic in isolation, milliseconds each | Most tests |
| Integration | Real database, queue, or HTTP boundary | A moderate number |
| Contract | Agreement between services or with an external API | One per boundary |
| End-to-end | A few critical journeys through the real stack | Very few |

Use the shape that fits your system: a service with mostly glue code may deserve more integration tests than unit tests. Decide, write the reasoning down, and stay consistent.

## Step 3: Set up the tooling

- Use the ecosystem's standard runner (pytest, JUnit, go test, Jest or Vitest, cargo test, xUnit) rather than a custom harness.
- Provide one command to run everything, one to run a file, and one to run by name or tag.
- Add a coverage tool and a way to separate test tiers by directory or tag (fast, integration, slow).
- Pin test dependencies and run on the same versions locally and in CI.

## Step 4: Make tests deterministic

- Inject a clock; never read the real time in assertions.
- Seed random generators and log the seed on failure.
- Replace the network with local fakes or recorded fixtures; use real infrastructure only in the integration tier, started per run (containers or in-memory equivalents).
- Give each test its own data and clean up after it. Never depend on test order.
- Avoid fixed sleeps; wait on a condition with a timeout.

## Step 5: Write good tests

1. Name the test for the behavior: "rejects expired token", not "test_validate_2".
2. Structure as arrange, act, assert, with one reason to fail.
3. Prefer real collaborators or fakes over mocks; mock only at slow, nondeterministic, or external boundaries.
4. Cover the happy path, boundaries (empty, max, off-by-one), invalid input, and failure of dependencies.
5. Use table-driven or parameterized tests for many input cases.
6. For a bug fix, write the failing test first, then fix.

## Step 6: Measure effectiveness

- Coverage shows what was never executed, not what was verified. Require it on changed lines rather than chasing a global figure.
- Run mutation testing on core logic: it changes the code and checks whether tests notice. Surviving mutants point to weak assertions.
- Spot-check: break a critical rule on purpose and confirm a test fails.

## Step 7: Integrate with CI

1. Run the fast tier on every push and pull request; block merge on failure.
2. Run integration and end-to-end tiers on merge to the main branch or on a schedule if they are slow.
3. Publish results and coverage as artifacts; keep run time visible and set a budget.
4. Run tests in parallel where isolation allows.

## Step 8: Keep the suite healthy

- Track flaky tests. Rerun-on-fail hides the problem; quarantine, then fix the cause (usually shared state, time, or ordering) within a set window.
- Delete tests that no longer protect a behavior.
- Review test changes as carefully as production changes.

## Success Criteria

- [ ] One documented command runs the whole suite from a clean checkout
- [ ] Three consecutive CI runs on unchanged code give identical results
- [ ] Every critical journey and business rule has at least one test, and each past production bug has a regression test
- [ ] Coverage on changed lines meets the agreed threshold, and a deliberate break of a core rule is caught
- [ ] The fast tier meets its time budget
- [ ] A failing test blocks merge

## Common Pitfalls

- Tests coupled to private structure, breaking on harmless refactors.
- Excessive mocking, so a green suite proves little about real behavior.
- A pyramid inverted into slow, brittle UI tests.
- Tests that depend on execution order or leftover data.
- Coverage targets met with assertion-free tests.
- Ignoring flakes until nobody trusts a red build.

## Related Workflows

- cicd-pipeline for gating merges on the suite
- api-design for contract tests
- component-architecture for designing seams that are easy to test