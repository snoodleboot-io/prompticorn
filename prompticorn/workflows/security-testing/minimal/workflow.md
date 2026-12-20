---
name: "security-testing"
description: Integrate security testing
---

## Purpose

Build security checks into the delivery process so vulnerabilities are found while they are cheap to fix, and prove that the controls actually work.

## Steps

1. **Define scope and risks.** List assets, entry points, data classes and trust boundaries. Rank by impact. Test the highest risks first.
2. **Pick tools by what each can see.** Secret scanning and dependency or SCA checks on every commit, static analysis (SAST) on pull requests, dynamic analysis (DAST) against a running staging build, and container or infrastructure scans on images and config.
3. **Add authorization and abuse tests.** Write tests for access control (one user reading another's data), authentication, input validation, rate limits and session handling. Tools rarely find these.
4. **Wire into CI.** Fast checks block merges, slower scans run nightly. Set a severity threshold and an agreed way to suppress false positives, with a reason and an expiry.
5. **Triage findings.** Confirm exploitability, assign severity and an owner, and set a fix deadline by severity.
6. **Schedule manual testing.** Do a penetration test or targeted review for new high-risk features and before major launches.
7. **Retest fixes** with a regression test that fails before the fix and passes after.

## Success Criteria

- Each in-scope entry point has at least one automated security check.
- The pipeline fails on new high-severity findings and on committed secrets.
- Every finding has an owner, severity and due date, and fixes carry regression tests.
- Access control is verified by tests using more than one role or tenant.
- Suppressions are documented and reviewed.

## Pitfalls

- Running a scanner and treating a clean report as proof of security.
- Alert floods nobody triages, so everything is ignored.
- Scanning only the code and not the dependencies, images and configuration.
- Testing in an environment that differs from production in authentication or headers.
- Testing against production data or systems without written permission.
