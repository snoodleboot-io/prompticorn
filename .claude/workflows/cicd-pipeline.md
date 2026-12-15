<!-- prompticorn: unit=agent/devops layer=builtin version=0.0.0-dev.0 digest=f4599bd366f62cc14476d2006f14db7b026f54b4c97a4b5c2324a5096564e77a -->
## Purpose

A pipeline is the only route from a developer's change to users, so its design determines both speed and safety. This workflow creates or improves a pipeline that is reproducible, fast to give feedback, and able to undo a bad release. It names categories of tools because the platform varies (GitHub Actions, GitLab CI, Jenkins, CircleCI, Buildkite, and others).

## When to Use This Workflow

- Setting up delivery for a new service
- Replacing manual or script-driven releases
- Reducing pipeline time or flakiness
- Adding security or compliance gates to delivery

## Step 1: Map the delivery path

1. Document the current flow from commit to production, including manual steps and approvals.
2. Decide the environments (development, staging, production) and what each is for.
3. Choose the branching and release model: trunk-based with feature flags, or release branches. Prefer short-lived branches and frequent merges.
4. Set targets: time for a pull request check, time from merge to production, and acceptable failure rate.

## Step 2: Build the artifact once

- Produce one versioned, immutable artifact per commit (a package, binary, or container image), tagged with the commit identifier.
- Make the build hermetic: pinned dependencies via a lockfile, pinned base images, and a cache keyed on those inputs.
- Store artifacts in a registry; record provenance (source commit, build run) and generate a software bill of materials where your policy asks for it.
- Environment differences belong in configuration, never in a rebuild.

## Step 3: Pull request checks

Run these on every pull request, in parallel where possible, and require them to merge:

1. Format and lint
2. Type check or compile
3. Unit tests with your coverage rule
4. Dependency vulnerability and license scan
5. Secret scan on the diff
6. Build of the artifact to prove it builds

Keep this stage within your time target; move anything slow to Step 4.

## Step 4: Post-merge verification

- Integration and contract tests against real or containerized dependencies.
- End-to-end tests for the critical journeys only.
- Static or dynamic security scans and container image scanning.
- Database migration check: apply to a copy of the schema and confirm it is backward compatible with the running version.
- Fail fast, and make failure output point to the cause.

## Step 5: Deploy progressively

| Strategy | Use when |
|----------|----------|
| Rolling | Stateless services with backward-compatible versions |
| Blue-green | You need an instant switch and instant rollback; can afford double capacity |
| Canary | You want real traffic to validate gradually, with metrics-driven promotion |
| Feature flags | You want to decouple deploy from release and ramp by cohort |

1. Deploy to staging automatically, run smoke tests.
2. Deploy to production with the chosen strategy and health checks tied to readiness, error rate, and latency.
3. Promote or halt automatically based on those signals.
4. Require manual approval only where policy requires it, and keep it a single click.

## Step 6: Rollback and recovery

- Rollback is redeploying the previous artifact, or flipping the flag or traffic switch.
- Database changes follow expand and contract: add first, migrate, then remove in a later release, so any version can run against the schema.
- Rehearse rollback on a schedule; a rollback never run is a guess.
- Record every deploy with who, what, and when for later diagnosis.

## Step 7: Secure the pipeline itself

- Use short-lived, federated credentials (OIDC to your cloud) instead of stored keys.
- Give each job the minimum permissions; separate build credentials from deploy credentials.
- Protect the main branch, require review, and restrict who can change pipeline definitions.
- Pin third-party actions or plugins to immutable versions; treat pull requests from forks as untrusted.
- Inject secrets from a secret store at deploy time and mask them in logs.

## Step 8: Measure and tune

- Track lead time for changes, deployment frequency, change failure rate, and time to restore.
- Cache dependencies, split slow suites, and run independent jobs in parallel.
- Quarantine flaky checks quickly; do not allow retries to hide them.
- Alert owners when the main branch pipeline is red and treat it as the top priority.

## Success Criteria

- [ ] Merge to main reaches production without manual build or copy steps
- [ ] The artifact promoted to production is the one that passed tests, identified by digest or version
- [ ] Pull request checks finish within the agreed time target
- [ ] A deliberate failing check blocks the release, verified once
- [ ] A rollback has been rehearsed and completes within the agreed time
- [ ] Pipeline credentials are short-lived and scoped, and no secrets appear in logs
- [ ] The pipeline definition is version controlled and reviewed

## Common Pitfalls

- Rebuilding for each environment, so production differs from what was tested.
- Pipelines that only the author understands, with logic hidden in unversioned job settings.
- Required checks with a high flake rate, leading to bypass habits.
- Migrations that break the previous version, making rollback impossible.
- Deploy credentials with broad, permanent access.
- Treating a green pipeline as proof of health without post-deploy verification.

## Related Workflows

- automated-testing for what each pipeline stage runs
- container-orchestration for the deploy target
- security-testing for scan stages