---
name: "microservices-architecture"
description: Design microservices systems
---

## Purpose

Decide whether to split a system into services and, if so, draw boundaries that let teams deploy independently without turning the system into a distributed monolith.

## Steps

1. **Justify the split.** Name the problem a monolith cannot solve: independent deploys, independent scaling, team ownership, or fault isolation. If you cannot, keep the monolith or make it modular.
2. **Find boundaries.** Use business capabilities and bounded contexts (event storming or domain mapping), not technical layers. Check that each service can own its data.
3. **Assign data ownership.** One service writes each table or collection. Others read through an API or events, never through a shared database.
4. **Pick communication per interaction.** Synchronous request and response for queries that need an answer now, asynchronous events for facts other services react to. Set timeouts, retries with backoff, and idempotency keys.
5. **Handle cross-service consistency.** Use sagas or compensating actions instead of distributed transactions.
6. **Build the platform floor first.** Automated deploys, health checks, centralized logs, metrics, distributed tracing and a service catalog.
7. **Migrate incrementally.** Extract one service at a time behind the existing interface and route traffic gradually.

## Success Criteria

- Each service has one owning team, one data store and a documented API contract.
- A service can be built, tested and deployed without deploying another.
- Contract tests catch breaking API changes before release.
- A request can be traced end to end across services.
- A failing dependency degrades the caller gracefully instead of cascading.

## Pitfalls

- A distributed monolith: services that must deploy together or call each other in long chains.
- Splitting by technical layer (a "database service") instead of business capability.
- Shared database tables that couple services silently.
- Nanoservices whose operational cost exceeds their value.
- No timeouts or circuit breakers, so one slow service stalls all callers.
