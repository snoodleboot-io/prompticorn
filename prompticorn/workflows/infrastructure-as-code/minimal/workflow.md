---
name: "infrastructure-as-code"
description: Manage infrastructure programmatically
---

## Purpose

Describe infrastructure in version-controlled code so environments are reproducible, reviewable and recoverable.

## Steps

1. **Inventory what exists.** List current resources, who owns them and which are hand-made. Choose a tool that fits the platform and team (Terraform or OpenTofu, Pulumi, CloudFormation or CDK, Bicep, Ansible for configuration).
2. **Set up remote state.** Store state in a shared backend with locking, encryption and restricted access. Never commit state to the repository.
3. **Structure the code.** Separate environments, keep reusable modules small with typed inputs and outputs, and pin provider and module versions.
4. **Import before you change.** Bring existing resources under management and confirm the plan shows no diff before editing anything.
5. **Add checks.** Format, validate, lint and run a policy or security scan in CI. Post the plan on each pull request.
6. **Apply through a pipeline.** Review the plan, then apply from CI with least-privilege credentials. Avoid console changes.
7. **Detect drift.** Run a scheduled plan, alert on differences, and reconcile in code.

## Success Criteria

- A new environment can be created from the repository alone, and a second plan shows no changes.
- State is remote, locked, encrypted and not in version control.
- Every change reaches production through a reviewed plan.
- No secrets appear in code, plan output or state outputs.
- Drift detection runs on a schedule and its alerts have an owner.

## Pitfalls

- Applying a plan nobody read, especially one that destroys and recreates a stateful resource.
- One giant state file, so every change risks everything and locks everyone.
- Unpinned provider versions that change a plan overnight.
- Hand edits in the console that the next apply silently reverts.
- Secrets stored in plain variables or committed tfvars files.
