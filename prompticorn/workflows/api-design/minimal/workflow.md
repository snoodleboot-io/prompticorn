---
name: "api-design"
description: Design REST, GraphQL, and gRPC APIs
---

## Purpose

Design an API contract that clients can depend on and that you can evolve without breaking them.

## Steps

1. **List consumers and use cases.** Name who calls the API (browser, mobile, partner, internal service) and the top tasks each needs.
2. **Pick the style.** REST for resource CRUD and caching, GraphQL for varied client-shaped reads, gRPC for internal low-latency calls with streaming.
3. **Model resources.** Use nouns, stable identifiers, and explicit relationships. Actions that are not CRUD get a named sub-resource or method.
4. **Write the contract first.** Author the OpenAPI, GraphQL schema, or `.proto` before any handler code, and review it with consumers.
5. **Define cross-cutting rules.** One error format, pagination, filtering, versioning, authentication, rate limits.
6. **Make writes safe to retry.** Idempotency keys for non-idempotent operations; define what a repeated request returns.
7. **Check compatibility.** Diff the new contract against the released one with a breaking-change checker for your spec format.
8. **Test against the contract.** Run contract or schema-conformance tests and one consumer-driven example per use case.

## Success Criteria

- The spec validates with a linter and is the single source for docs and clients.
- The breaking-change diff against the last release is empty, or each break is versioned and announced.
- Every endpoint documents its auth requirement, error responses, and pagination behavior.
- A retried POST/PUT does not create duplicates.

## Pitfalls

- Leaking database structure or internal IDs into the public shape.
- Returning different error shapes per endpoint.
- Unbounded list responses with no pagination.
- Treating adding a required field or changing an enum as non-breaking.
