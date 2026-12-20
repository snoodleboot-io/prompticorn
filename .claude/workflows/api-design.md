<!-- prompticorn: unit=agent/backend layer=builtin version=0.0.0-dev.0 digest=3b4ab5117d001d6b677481eede4339153c38653b173e03eb8f8622e5bcf479b7 -->
## Purpose

An API is a promise made to clients you cannot redeploy. This workflow produces a contract-first design that is consistent, safe to retry, and evolvable without breaking existing consumers. It applies to REST, GraphQL, and gRPC alike; where the guidance differs by style, it says so.

## When to Use This Workflow

- Introducing a new public, partner, or internal service API
- Adding a resource or operation family to an existing API
- Preparing a version change or deprecation
- Reviewing an API someone else proposed

## Step 1: Establish consumers and use cases

1. List every consumer class: first-party web or mobile, third-party developers, internal services, batch jobs.
2. For each, write the top three tasks in the form "caller does X to achieve Y". These become the acceptance examples later.
3. Record non-functional needs: latency budget, payload sizes, offline tolerance, expected request volume, and whether callers can upgrade quickly.

Checkpoint: if you cannot name a real consumer for an operation, do not design it yet.

## Step 2: Choose the API style

| Need | Lean toward |
|------|-------------|
| Public, cacheable, resource-oriented | REST over HTTP with JSON |
| Many client shapes, over- and under-fetching problems | GraphQL |
| Internal service-to-service, streaming, strict schemas | gRPC with protobuf |

Mixing is fine (public REST, internal gRPC). Decide per boundary and record the reason.

## Step 3: Model resources and operations

- Name resources with plural nouns and stable, opaque identifiers (UUID or prefixed ID). Never expose auto-increment keys if enumeration is a risk.
- Express relationships as links or nested paths no deeper than two levels.
- Map operations to the style's idioms: HTTP verbs and status codes for REST, queries and mutations for GraphQL, unary and streaming methods for gRPC.
- For actions that are not CRUD (cancel, publish, transfer), use an explicit sub-resource or custom method, not a boolean flag on update.
- Decide which fields are read-only, which are required on create, and which can be patched. Document each.

## Step 4: Write the contract first

Author the machine-readable spec before implementation: OpenAPI for REST, SDL for GraphQL, `.proto` for gRPC.

1. Lint it with your ecosystem's spec linter.
2. Include examples for every request and response.
3. Have at least one consumer review it and try to code against a mock generated from the spec.
4. Generate server stubs, client SDKs, and reference docs from this one source rather than maintaining them by hand.

## Step 5: Define the cross-cutting conventions

Settle each of these once, for the whole API:

- **Errors:** one structure everywhere (for REST, RFC 9457 problem details or an equivalent), with a machine-readable code, a human message, and a field pointer for validation failures. Never return 200 for a failure.
- **Pagination:** cursor-based for large or changing collections, with a maximum page size and a stable sort order. Offset paging only for small, static sets.
- **Filtering and sorting:** an allow-list of fields; reject unknown parameters rather than ignoring them.
- **Versioning:** pick a mechanism (path prefix, header, or schema evolution for GraphQL and protobuf) and a deprecation policy with a minimum notice period.
- **Authentication and authorization:** state the scheme (OAuth 2.0 bearer, mTLS, API key), the scopes, and which endpoints are public. Authorize per object, not just per route.
- **Rate limits and quotas:** publish limits and return a retry hint when exceeded.
- **Time and money:** ISO 8601 UTC timestamps, integer minor units with a currency code.

## Step 6: Design for retries and concurrency

- Safe and idempotent methods (GET, PUT, DELETE) must be repeatable without extra effects.
- For POST and other non-idempotent writes that matter (payments, orders), accept a client-supplied idempotency key, store the first result, and return it for repeats within a retention window.
- Support optimistic concurrency (ETag with If-Match, or a version field) where concurrent edits are plausible.
- Define timeouts and what a client should do on an ambiguous failure.

## Step 7: Check backward compatibility

Compare the new spec against the last released spec using a breaking-change detector for your format. Treat these as breaking:

- Removing or renaming a field, endpoint, enum value, or method
- Making an optional input required, or narrowing accepted values
- Changing a field's type, format, or meaning
- Changing default behavior or sort order
- For protobuf, reusing or renumbering a field tag

Additive changes (new optional field, new endpoint) are compatible, but consumers must tolerate unknown fields. If a break is unavoidable, introduce a new version, run both, and publish the deprecation date.

## Step 8: Implement and verify

1. Implement behind the contract; fail the build when the implementation drifts from the spec.
2. Run schema-conformance or contract tests against the running service.
3. Add negative tests: bad auth, missing fields, oversized pages, duplicate idempotency keys.
4. Exercise the main use cases through a generated client.
5. Load-test list endpoints at the maximum page size.

## Step 9: Publish and operate

- Publish rendered reference docs with the examples from Step 4.
- Add a changelog and a deprecation notice process.
- Emit per-endpoint metrics for latency, error rate, and version usage so you know when an old version can be retired.

## Success Criteria

- [ ] The spec lints cleanly and is the source of generated docs and clients
- [ ] The breaking-change diff against the previous release is empty or explicitly versioned
- [ ] Every operation lists its auth requirement, error cases, and pagination or limits
- [ ] All errors share one structure and use correct status or error codes
- [ ] Retrying a write with the same idempotency key yields one effect
- [ ] Contract tests pass in CI against the running service
- [ ] A consumer built a working call from the docs alone

## Common Pitfalls

- Exposing the database schema or internal IDs, which freezes your storage design.
- Verbs in paths and ad hoc custom actions that grow without a pattern.
- Offset pagination over data that changes, causing skipped or duplicated items.
- Silent acceptance of unknown query parameters, which hides client typos.
- Authorizing the route but not the object, leading to broken object-level access.
- GraphQL schemas with no depth or complexity limits.
- Treating "adding a required field" or "tightening validation" as non-breaking.
- Writing the spec after the code, so it documents accidents instead of intent.

## Related Workflows

- authentication-authorization for the identity and permission model
- caching-strategy for HTTP cache headers and edge caching
- automated-testing for contract test placement in the suite