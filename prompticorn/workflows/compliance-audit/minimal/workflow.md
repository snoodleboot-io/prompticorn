---
name: "compliance-audit"
description: Ensure regulatory compliance
---

## Purpose

Determine which obligations apply, show with evidence that controls meet them, and close the gaps in a tracked way.

## Steps

1. **Set scope.** Name the framework (SOC 2, ISO 27001, GDPR, HIPAA, PCI DSS, or other), the systems, data types, and period in scope.
2. **Build the control map.** Translate each requirement into a control with an owner, and note where one control satisfies several frameworks.
3. **Collect evidence.** For each control, gather configuration exports, access reviews, tickets, logs, and policy documents with dates.
4. **Test the controls.** Check design (does it address the requirement?) and operation (did it run throughout the period?), by sampling.
5. **Record findings.** State the requirement, what was observed, the evidence, severity, and root cause.
6. **Remediate.** Assign an owner and due date to each finding; retest after the fix.
7. **Report and schedule.** Summarize status for stakeholders and set the next review date.

## Success Criteria

- Every in-scope requirement maps to a control, an owner, and at least one dated evidence item.
- Each finding has severity, owner, due date, and a retest result.
- Evidence is reproducible by someone other than its collector.
- Exceptions are approved in writing with an expiry.

## Pitfalls

- Scoping so narrowly that the audited system is not the one holding the data.
- Policies that describe intent but no evidence shows they operate.
- Evidence collected once at audit time instead of continuously.
- Treating the report as the end; unresolved findings recur next cycle.
