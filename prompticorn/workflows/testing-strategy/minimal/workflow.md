---
name: "testing-strategy"
description: Design comprehensive testing approach
---

## Purpose

Decide what to test, at which level, with which tools and when, so the suite catches the failures that matter at a cost the team can sustain.

## Steps

1. **Rank risks.** List the features and failure modes by business impact and likelihood. Include money, data loss, security, and the areas that change often or have broken before.
2. **Choose levels by risk.** Unit tests for logic and edge cases, integration tests for boundaries (database, queue, HTTP clients), a few end-to-end tests for critical user journeys, and contract tests where teams share an API.
3. **Set the shape.** Many fast tests at the bottom, fewer slower ones above. Decide the target run time for each level.
4. **Pick tools and conventions.** Use the language's standard test runner, a naming and layout convention, and a policy on mocks: fake external services, not your own code.
5. **Plan test data.** Use factories or builders, isolated and repeatable data, and no dependence on test order or shared mutable state.
6. **Set quality gates.** Run tests on every pull request, measure coverage on changed code as a signal, and consider mutation testing for critical modules.
7. **Handle flakiness.** Quarantine and fix flaky tests promptly, and track the flake rate.
8. **Review quarterly.** Remove tests that never fail or duplicate others, and add tests for each escaped bug.

## Success Criteria

- A written risk list maps each high-risk area to specific tests.
- The fast suite runs in minutes on every pull request.
- Every critical journey has an end-to-end test and every escaped defect has a regression test.
- The flake rate is tracked and below an agreed threshold.
- A new engineer can run the full suite with one documented command.

## Pitfalls

- Chasing a coverage percentage instead of covering risks.
- An inverted pyramid of slow, brittle end-to-end tests.
- Mocking so much that tests pass while the real integration fails.
- Tests that depend on order, the clock, or shared data.
- Ignoring flaky tests until nobody trusts a failure.
