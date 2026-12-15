---
name: "authentication-authorization"
description: Implement auth systems
---

## Purpose

Establish who a caller is, and what that caller may do, without storing secrets you do not need to hold.

## Steps

1. **Inventory actors and resources.** Users, services, admins, third parties; and the objects and actions they touch.
2. **Choose the identity source.** Prefer a managed identity provider speaking OIDC or SAML over hand-rolled password storage.
3. **Choose credentials and session model.** Passkeys or password plus MFA for people; short-lived tokens or mTLS for services.
4. **Choose the authorization model.** Roles for coarse access, attribute or relationship rules for per-object access.
5. **Enforce on the server, centrally.** One policy check applied to every request path, default deny.
6. **Handle the lifecycle.** Registration, recovery, rotation, revocation, logout, and account lockout or throttling.
7. **Log and test.** Record auth decisions; write tests for each role and for cross-tenant access.

## Success Criteria

- A request with no, expired, or tampered credentials is rejected on every endpoint.
- A user cannot read or modify another user's object by changing an ID.
- Tokens have an expiry and a tested revocation path.
- Login and permission changes appear in the audit log.

## Pitfalls

- Checking permissions only in the UI or only at the route, not on the object.
- Storing passwords with a fast hash instead of a slow, salted one (argon2, bcrypt, scrypt).
- Long-lived bearer tokens in local storage with no rotation.
- Trusting role or tenant claims sent by the client.
