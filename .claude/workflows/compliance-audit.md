<!-- prompticorn: unit=agent/compliance layer=builtin version=0.0.0-dev.0 digest=e4535d0d5977081e03a7783f8dddb1b8d511c69c2e2a2392613d66f197f22de5 -->
## Purpose

A compliance audit answers a specific question: do your controls meet the requirements of a named framework, and can you prove it? This workflow prepares for, performs, or follows up an audit (internal readiness or external) so that the answer rests on evidence rather than assertion.

## When to Use This Workflow

- Preparing for a certification or attestation (SOC 2, ISO 27001, PCI DSS)
- Assessing regulatory obligations (GDPR, HIPAA, sector rules) for a product
- Running a periodic internal audit
- Responding to a customer security questionnaire or regulator request

## Step 1: Determine scope and applicability

1. Identify which regimes apply from what you do and where: data subjects' location, data categories (personal, health, payment), industry, and contractual commitments.
2. Define the system boundary: services, infrastructure, vendors and subprocessors, offices, and people who touch in-scope data.
3. Set the audit period (a point in time, or a window such as twelve months).
4. Record exclusions and the reason for each; auditors will ask.

Checkpoint: a data inventory showing where regulated data is stored, processed, and transferred. Without it the scope is a guess.

## Step 2: Build the control and requirement map

1. List requirements from the framework text (criteria, clauses, articles, or controls).
2. For each, define a control: a specific, repeatable activity or technical setting, such as "access to production is reviewed quarterly by the system owner".
3. Assign an owner and a frequency (continuous, daily, quarterly, annual).
4. Cross-map controls across frameworks so one control serves many requirements.
5. Identify gaps where no control exists. These become findings or work items immediately.

## Step 3: Define the evidence for each control

| Control type | Typical evidence |
|--------------|------------------|
| Access control | User and role export, access review sign-off, joiner/mover/leaver tickets |
| Change management | Pull requests with approval, deployment logs, emergency change records |
| Encryption | Configuration showing algorithms and key management, certificate inventory |
| Logging and monitoring | Log retention settings, alert rules, incident tickets |
| Vendor management | Due diligence records, contracts, data processing agreements |
| Policy and training | Approved dated policies, acknowledgements, training completion |
| Incident response | Plan, test records, post-incident reviews |
| Backup and recovery | Schedule, restore test results |

Each item must show date, source system, and who collected it. Prefer system-generated exports over screenshots, and automate recurring collection.

## Step 4: Test the controls

- **Design test:** read the control and ask whether, if it operated, it would meet the requirement.
- **Operating effectiveness test:** pick a sample across the period (for example, ten changes or five terminated users) and verify each instance followed the control.
- Re-perform where practical: re-run the query or recompute the report yourself rather than accepting a summary.
- Note population completeness: confirm the list you sampled from is the full list.

## Step 5: Document findings

For each exception record:

1. The requirement and control tested
2. What you observed and the evidence reference
3. Severity (impact times likelihood, or the auditor's scale)
4. Root cause, not just symptom (for example, "no automated deprovisioning", not "one user kept access")
5. Recommended action

Separate control failures (the control did not operate) from design gaps (the control does not exist or does not address the requirement).

## Step 6: Remediate and retest

- Assign an owner and due date to each finding; track in the same system as engineering work.
- Fix the process, then the instance: revoke the stale account, and automate the review that missed it.
- Where remediation takes time, document a compensating control and a time-limited, approved exception.
- Retest after remediation and attach new evidence.

## Step 7: Report and sustain

- Summarize for leadership: scope, result, open findings by severity, trend since the last cycle.
- Provide auditors a single index mapping each requirement to its control, owner, and evidence location.
- Move toward continuous monitoring: scheduled evidence collection, alerting when a control drifts.
- Schedule the next review, and add triggers for off-cycle reassessment (new product, new data type, acquisition, major vendor change).

## Success Criteria

- [ ] Scope statement, data inventory, and exclusions are written and approved
- [ ] Every in-scope requirement maps to a control with an owner
- [ ] Every control has dated, reproducible evidence from the audit period
- [ ] Sampling covered the full period and the populations were verified complete
- [ ] Each finding has root cause, severity, owner, due date, and retest status
- [ ] Exceptions carry written approval and an expiry date

## Common Pitfalls

- Auditing the policy rather than the practice.
- Evidence gathered in a rush that cannot be reproduced.
- Treating a point-in-time snapshot as proof of operation over a period.
- Forgetting vendors and subprocessors that hold in-scope data.
- Screenshots with no date or source.
- Owners who learn of their controls only during the audit.
- Fixing the one sampled instance and not the cause.

## Related Workflows

- security-audit-maintenance for recurring security checks
- data-encryption for encryption control evidence
- authentication-authorization for access review controls