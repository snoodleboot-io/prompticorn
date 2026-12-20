---
name: "cicd-pipeline"
description: Build automated deployment pipelines
---

## Purpose

Turn a commit into a verified, deployable artifact and a controlled release, the same way every time.

## Steps

1. **Define the path to production.** List the environments, who approves what, and the target time from merge to deploy.
2. **Build once.** Produce one immutable, versioned artifact (package, image) per commit; promote that same artifact through environments.
3. **Gate with fast checks.** Format, lint, type check or compile, unit tests, dependency and secret scans, run on every pull request.
4. **Add slower checks.** Integration and end-to-end tests, image scanning, and migrations dry-run before release.
5. **Deploy progressively.** Staging first, then production with rolling, canary, or blue-green release and automatic health checks.
6. **Plan the rollback.** Redeploying the previous artifact must work in minutes; test it.
7. **Handle secrets and config safely.** Inject at deploy time from a secret store, with least-privilege pipeline credentials.
8. **Measure.** Track lead time, deploy frequency, failure rate, and recovery time.

## Success Criteria

- A merge to the main branch reaches production with no manual build steps.
- The artifact deployed to production is byte-identical to the one tested.
- A failing check blocks release; a bad deploy rolls back automatically or in one command.
- The pipeline definition lives in the repository and is reviewed like code.

## Pitfalls

- Rebuilding per environment, so what you tested is not what you shipped.
- Long-lived cloud credentials stored in pipeline variables.
- Flaky required checks that teach people to bypass the gate.
- Rollback that has never been exercised.
