<!-- prompticorn: unit=agent/security layer=builtin version=0.0.0-dev.0 digest=0bbc2731dcd4780c388b2c34f7bfc6887def4dfd350942e54550df6b9f795599 -->
## Purpose

Security testing is a layered set of checks, each with a different blind spot. Static tools read code, dynamic tools probe a running system, dependency scanners check what you imported, and humans find logic flaws. This workflow combines them and puts them where developers will see the results.

## When to Use This Workflow

- Adding security checks to a pipeline for the first time.
- Preparing a high-risk feature or a launch.
- Responding to an audit or customer questionnaire.
- Noticing that findings arrive too late, from a yearly test.

## Phase 1: Scope and prioritize

1. Inventory what you protect: data classes (credentials, personal data, payments), internet-facing endpoints, admin interfaces, background workers, third-party integrations and build systems.
2. Draw trust boundaries and list entry points: HTTP routes, message consumers, file uploads, webhooks, command-line arguments and deserialized data.
3. Rank by the damage of compromise and the likelihood of attack. Test the top of the list first and more deeply.
4. State what is out of scope and what you are not allowed to touch, such as third-party services and production data.

## Phase 2: Choose tools by capability

| Technique | Finds | Misses |
|-----------|-------|--------|
| Secret scanning | Committed keys and tokens | Secrets in other systems |
| Dependency or SCA scanning | Known vulnerable libraries, license issues | Flaws in your own code, unreported vulnerabilities |
| SAST (static analysis) | Injection patterns, unsafe APIs, hard-coded values | Runtime configuration, business logic |
| DAST (dynamic scanning) | Missing headers, reflected injection, exposed endpoints | Authenticated depth unless configured, logic flaws |
| Container and IaC scanning | Root containers, open ports, public storage | Application flaws |
| Fuzzing | Crashes and parser bugs | Authorization flaws |
| Manual testing and code review | Logic and authorization flaws, chained issues | Breadth at scale |

Pick at least one tool per row that matters for your stack, using the open-source or commercial tool that supports your languages.

## Phase 3: Write the tests tools cannot

1. **Access control.** For each endpoint, test as an anonymous user, a low-privilege user, a user in another tenant, and an admin. Assert that only allowed combinations succeed. Include direct object references, such as changing an id in the request.
2. **Authentication and sessions.** Test lockout and rate limits, password reset flows, token expiry and revocation, and logout invalidation.
3. **Input handling.** Send malformed, oversized and unexpected-type input, and injection payloads for the contexts in use (SQL, shell, template, HTML, path).
4. **Business logic abuse.** Replay requests, skip workflow steps, use negative or huge quantities and race parallel requests.
5. **Configuration.** Check security headers, TLS settings, error messages that leak internals, debug endpoints and default credentials.
Keep these as ordinary automated tests in your test runner so they run on every build.

## Phase 4: Integrate into the pipeline

1. On every commit: secret scan, dependency scan and fast linters, in under a few minutes.
2. On every pull request: SAST on changed code and the security test suite.
3. Nightly or on release candidates: DAST against a deployed staging build with authenticated sessions, container image scan and IaC scan.
4. Set thresholds: block on high-severity or secrets, report the rest. Record why a rule is suppressed, who approved and when it expires.
5. Send results where developers work, such as pull request comments and the issue tracker, not a separate dashboard.

## Phase 5: Triage and fix

1. Confirm each finding is real and reachable. Reproduce it or mark it a false positive with a reason.
2. Rate severity by exploitability and impact in your context, not the tool's default label.
3. Assign an owner and a deadline by severity, for example days for critical and weeks for medium.
4. Fix the root cause, such as a missing authorization check in a shared layer, not only the one reported route.
5. Add a regression test that fails before the fix and passes after.

## Phase 6: Manual testing

1. Run a penetration test or focused review before major launches, after architectural changes and at a regular interval.
2. Give testers the architecture, test accounts and the list of past findings so they spend time on depth.
3. Use a written rules-of-engagement document that covers scope, timing, and data handling. Never test systems you are not authorized to test.

## Phase 7: Measure and maintain

1. Track time to fix by severity, the number of open findings by age and the false-positive rate per tool.
2. Retire noisy rules, tune thresholds and keep tool and rule databases updated.
3. Feed incidents and external reports back into new automated tests.

## Success Criteria

- Each in-scope entry point has a documented check, automated where possible.
- Pipelines block on committed secrets and new high-severity findings.
- Access control tests use multiple roles and tenants and pass.
- Every finding has an owner, severity and due date, and the fixed ones have regression tests.
- Suppressions have reasons and expiry dates, and open findings are trending down.

## Common Pitfalls

- Believing a green scan means the system is secure. Scanners cannot see authorization and logic flaws.
- Enabling every rule at once, producing thousands of alerts that nobody reads.
- Scanning without authentication, so DAST only touches the login page.
- Fixing the symptom in one route while the same flaw exists in ten others.
- Running tests against production or third parties without permission.
- Letting suppressions accumulate with no reason or review date.

## Related

Pair with vulnerability assessment for prioritizing and tracking findings, and with infrastructure-as-code for configuration scanning.

## Deliverables

- A scope document with assets, entry points and risk ranking.
- A tool matrix showing which technique covers which risk and where the gaps remain.
- The pipeline configuration with thresholds and the suppression policy.
- The automated access-control and abuse test suite.
- A findings register with owner, severity, due date and verification status.