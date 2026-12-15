<!-- prompticorn: unit=agent/devops layer=builtin version=0.0.0-dev.0 digest=bcf54a291d2329e3683d267b1eab6016561ad55d06c2a01c6f0143a1b16ca625 -->
## Purpose

Treat infrastructure like software: declared in code, reviewed, tested, versioned and applied by automation. This workflow takes a team from manually created resources to a repeatable, auditable setup, or extends an existing one safely.

## When to Use This Workflow

- Starting a new environment or project.
- Moving hand-built resources under code management.
- Splitting an oversized configuration or adding a new environment.
- Introducing review, policy checks or drift detection.

## Phase 1: Inventory and choose tooling

1. List resources by environment, and mark which were created by hand, by script or by another tool. Record the owner of each.
2. Identify what is risky to touch: databases, storage with data, DNS, identity and anything with a long creation time.
3. Choose the tool by fit, not fashion.
   - Declarative provisioning with a state file (Terraform, OpenTofu, Pulumi) suits multi-cloud and long-lived resources.
   - Provider-native tools (CloudFormation or CDK, Bicep, Deployment Manager) suit single-cloud teams who want no state backend.
   - Configuration management (Ansible, Chef, Salt) suits OS and application configuration.
   - Kubernetes manifests, Helm or Kustomize suit cluster workloads, ideally reconciled by a GitOps controller.
4. Decide the language the team can review. A tool nobody can read in a pull request will be bypassed.

## Phase 2: State and access

1. Put state in a shared remote backend (object storage with versioning, or a managed service) with locking enabled.
2. Encrypt state at rest and limit read access. State often contains secrets in plain text.
3. Create a separate state per environment and per blast-radius boundary, such as network, data and application layers.
4. Give the pipeline a dedicated identity with only the permissions it needs, using short-lived credentials (OIDC federation) rather than long-lived keys.

## Phase 3: Structure the code

1. Use one directory or workspace per environment with the same modules and different variables. Avoid copy-pasted environment folders that diverge.
2. Build modules around one concept (a network, a database, a service) with a small set of typed, validated inputs and explicit outputs. Avoid modules that wrap a single resource without adding policy.
3. Pin the tool version, every provider and every module to a version or digest. Commit the dependency lock file.
4. Tag every resource with owner, environment and cost center, using a shared default-tags mechanism.
5. Pass secrets by reference to a secret manager, never as literal values or committed variable files.

## Phase 4: Adopt existing resources

1. Write code for one resource group at a time.
2. Import the real resources into state, using the tool's import mechanism.
3. Run a plan. The target is an empty plan. Any diff means the code does not describe reality yet, so fix the code, not the resource.
4. Only after an empty plan, make intended changes in separate commits.
5. Protect stateful resources with lifecycle guards (prevent destroy, deletion protection) before anything else.

## Phase 5: Validate in CI

On every pull request run, in this order:

1. Format check and syntax validation.
2. Linter for the tool (tflint, cfn-lint, ansible-lint, kube-linter or similar).
3. Static security and policy scan (checkov, tfsec, trivy config, OPA or Conftest rules) for public storage, open ingress, unencrypted data and missing tags.
4. A plan against the target environment, posted to the pull request.
5. Where practical, an integration test that creates the module in a throwaway environment, checks it, and destroys it.

Review the plan, not only the code. Look at each resource marked for replace or destroy and ask what data it holds.

## Phase 6: Apply

1. Apply from the pipeline after approval, using the exact saved plan that was reviewed.
2. Promote through environments in order: development, staging, production.
3. Restrict console and CLI write access in production, with a documented break-glass process that requires a follow-up code change.
4. Keep applies small and frequent. Large infrequent applies hide risk.

## Phase 7: Detect and fix drift

1. Run a scheduled read-only plan per environment.
2. Alert when it is not empty, and route the alert to the resource owner.
3. Decide for each difference whether the code or the reality is right, then change one to match the other. Do not leave it for the next apply to surprise someone.
4. Record recurring drift sources, such as autoscaling or an external controller, and tell the tool to ignore those attributes deliberately.

## Success Criteria

- A fresh environment can be built from the repository, and the next plan is empty.
- State is remote, locked, encrypted and excluded from version control.
- Providers and modules are pinned, and the lock file is committed.
- CI runs format, lint, security scan and plan on every pull request, and production applies only from the pipeline.
- Secrets are referenced, not stored, and a scan of the repository finds none.
- Scheduled drift detection runs and each alert is triaged.

## Common Pitfalls

- Approving a plan that replaces a database or volume because the diff was long and the replace was buried.
- A single state for everything, giving slow plans, wide blast radius and lock contention.
- Floating provider versions that quietly change behavior.
- Console hotfixes during an incident that are never reflected in code.
- Modules with dozens of optional flags that nobody can reason about.
- Using loops over resource lists that reorder and cause unintended destroys. Prefer stable keys.
- Writing code that cannot be applied from nothing because it relies on an earlier manual step.

## Related

Pair with disaster recovery, so the environment can be rebuilt from this code, and with security testing for policy scans.