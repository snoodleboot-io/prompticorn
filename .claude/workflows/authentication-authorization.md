<!-- prompticorn: unit=agent/security layer=builtin version=0.0.0-dev.0 digest=86aef80041ee31c80c6e666bd2f6bb457abafa70497d5955a6abfd9a249215c1 -->
## Purpose

Authentication answers "who is this?" and authorization answers "may they do this to that object?". They fail in different ways and need separate designs. This workflow takes a system from requirements to an enforced, tested, and observable access model.

## When to Use This Workflow

- Adding login or service-to-service identity to a system
- Introducing roles, teams, tenants, or sharing
- Migrating identity providers or session mechanisms
- Responding to an access-control finding in a review or audit

## Step 1: Map actors, assets, and trust boundaries

1. List actor types: end users, admins, support staff, internal services, third-party integrations, anonymous visitors.
2. List protected resources and the actions on them (read, create, update, delete, share, export).
3. Mark trust boundaries: browser to server, service to service, tenant to tenant.
4. Note regulatory constraints on identity data (consent, residency, retention).

Output: an actor-by-resource-by-action table. It becomes the test matrix in Step 8.

## Step 2: Choose the authentication approach

| Context | Preferred approach |
|---------|--------------------|
| People, web or mobile | Delegate to an identity provider using OpenID Connect (authorization code flow with PKCE) |
| Enterprise customers | SAML or OIDC federation with SCIM provisioning where needed |
| Service to service | Workload identity, mTLS, or OAuth client credentials with short-lived tokens |
| Third-party API access | OAuth 2.0 with scoped, user-consented grants |

Build your own credential storage only if you must. If you do:

- Hash passwords with a memory-hard algorithm (argon2id, scrypt) or bcrypt, with per-user salts and a tuned cost.
- Check new passwords against a breached-password list; favor length over composition rules.
- Offer a second factor, preferring phishing-resistant options (passkeys / WebAuthn) over SMS.

## Step 3: Design sessions and tokens

- Browser sessions: server-side session ID in a cookie marked HttpOnly, Secure, and SameSite, with CSRF protection for state-changing requests.
- Bearer tokens: short access-token lifetime (minutes), a rotating refresh token, and audience and issuer validation. Verify signatures with the algorithm you expect, never the one the token claims.
- Decide revocation: server-side session deletion, a token deny-list, or short lifetimes plus refresh revocation.
- Never put secrets or mutable permissions in a token that cannot be revoked in time.

## Step 4: Design authorization

Pick the simplest model that fits, and layer if needed:

1. **Role-based (RBAC):** roles map to permission sets; good for coarse admin, editor, viewer splits.
2. **Attribute-based (ABAC):** decisions use attributes of subject, resource, and context (department, region, time).
3. **Relationship-based (ReBAC):** access flows from relationships such as owner, member of team, shared with; good for documents and workspaces.

Rules to apply regardless:

- Default deny; permissions are additive and explicit.
- Check authorization on every object access, not once per session. Tenant ID comes from the verified identity, never from a request parameter.
- Separate who can act from who can grant. Limit privilege escalation paths.
- Keep policy in one place (a policy module or engine), not scattered in handlers.

## Step 5: Enforce centrally

1. Put authentication in middleware or a gateway so no route is reachable without it unless explicitly marked public.
2. Call the authorization check inside the service layer next to data access so batch jobs and internal callers are covered too.
3. List public endpoints explicitly and review that list on every change.
4. Return 401 for unauthenticated and 403 for unauthorized; use 404 where revealing existence would leak information.

## Step 6: Cover the account lifecycle

- Registration with verified email or phone; protection against account enumeration in messages and timing.
- Password reset and account recovery that cannot be used to take over an account (single-use, expiring links; re-authentication for sensitive changes).
- Rate limiting and lockout or progressive delay on login and reset endpoints.
- Credential and key rotation, device and session listing, "log out everywhere".
- Offboarding: disabling a user revokes sessions and tokens and removes service credentials.

## Step 7: Instrument and audit

- Log logins, failures, MFA events, token issuance, permission changes, and every denied access with actor, resource, and reason. Never log credentials or tokens.
- Alert on bursts of failures, impossible travel, and privilege changes.
- Retain logs per your compliance requirements.

## Step 8: Test the access model

1. For each cell in the Step 1 matrix, write a test for allowed and denied.
2. Test horizontal access: user A requests user B's object by ID, in the same tenant and across tenants.
3. Test vertical access: a low-privilege user calls admin endpoints.
4. Test expired, tampered, wrong-audience, and revoked tokens, plus replayed or fixated sessions.
5. Run a dependency check on the auth libraries and a static or dynamic scan for access-control weaknesses.

## Success Criteria

- [ ] Every non-public endpoint rejects missing, expired, and invalid credentials
- [ ] The actor/resource/action matrix has a passing allow and deny test for each cell
- [ ] Object-level access checks use the tenant and user from verified identity
- [ ] Revocation works within the documented time bound, verified by test
- [ ] Passwords, if stored, use a memory-hard or adaptive hash; no secrets appear in logs
- [ ] Denied and privileged actions are visible in the audit log

## Common Pitfalls

- Confusing authentication with authorization and assuming a valid login implies permission.
- Insecure direct object references: trusting an ID from the URL or body.
- Accepting the `none` algorithm or unverified signatures on tokens.
- Role checks hardcoded across handlers, drifting out of sync.
- Reset flows that leak whether an account exists.
- Rolling your own cryptography or session scheme.
- Granting broad service credentials that never expire.

## Related Workflows

- data-encryption for protecting stored credentials and tokens
- api-design for scopes and error semantics
- compliance-audit for evidence of access reviews