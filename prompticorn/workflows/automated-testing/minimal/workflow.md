---
name: "automated-testing"
description: Implement automated testing suites
---

## Purpose

Build a suite that catches regressions quickly, runs in CI on every change, and can be trusted when it fails.

## Steps

1. **Find what must not break.** List critical user journeys, business rules, and integration points; rank by risk.
2. **Shape the suite.** Many fast unit tests, fewer integration tests at real boundaries, a handful of end-to-end tests for the critical journeys.
3. **Set up the runner.** Use the project's standard test runner, one command to run everything, one to run a single test.
4. **Make tests deterministic.** Control time, randomness, network, and ordering; each test creates its own data.
5. **Write tests first for risky logic.** Arrange, act, assert; one behavior per test, named for the behavior.
6. **Measure.** Track coverage on changed code and, where affordable, mutation score on core logic.
7. **Wire into CI.** Fast tests on every push, slow tests on merge or schedule, failures block merge.
8. **Quarantine flakes.** Fix or remove any test that fails intermittently within a day.

## Success Criteria

- The full suite passes from a clean checkout with one command.
- Three consecutive runs give identical results (no flakes).
- Deliberately breaking a critical rule makes at least one test fail.
- The fast tier finishes in minutes, not tens of minutes.

## Pitfalls

- Asserting on implementation details so every refactor breaks tests.
- Shared mutable fixtures that make tests order-dependent.
- Mocking so much that tests verify the mocks only.
- Chasing a coverage number with assertion-free tests.
