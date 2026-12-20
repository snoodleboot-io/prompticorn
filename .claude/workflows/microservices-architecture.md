<!-- prompticorn: unit=agent/backend layer=builtin version=0.0.0-dev.0 digest=cf96185ad2814d3bcbab86d18388087ac64545e39d7e25dabf3cbd88644bee24 -->
## Purpose

Microservices trade simple code for operational complexity, in return for independent delivery and scaling. This workflow helps decide whether that trade pays off, then design service boundaries, data ownership, communication and operations so that it does.

## When to Use This Workflow

- Deciding whether to split a monolith or build a new system as services.
- Reviewing an existing service landscape that has become slow to change.
- Defining a new service and where it fits.
- Planning an incremental extraction.

## Phase 1: Decide whether to split

1. Write down the concrete pain: teams blocked on each other's releases, one component needing much more scale, a part of the system that must stay up when another fails, or different technology needs.
2. Check the preconditions. You need automated deployment, monitoring, a team able to run production services, and clear ownership. Without them, services multiply failures.
3. Consider a modular monolith first: enforced module boundaries inside one deployable unit. It captures much of the benefit at a fraction of the cost and can be split later.
4. Record the decision and the evidence in a short architecture decision record.

## Phase 2: Discover boundaries

1. Run an event-storming or domain-mapping session with the people who know the business. Identify aggregates, commands, events and the language each group uses.
2. Draw bounded contexts where the same word means different things (an "order" in sales versus fulfilment). Each context is a candidate service.
3. Map team ownership. A service should fit within one team's ability to understand and operate it.
4. Test each candidate boundary.
   - Can it change without coordinating releases with another service?
   - Does it own the data it needs to answer most of its requests?
   - Does a typical business operation touch one service, or five?
5. Merge candidates that always change together. Splitting later is easier than merging later.

## Phase 3: Define data ownership

1. Give each piece of data exactly one writing service.
2. Forbid cross-service database access. If another service needs the data, expose an API or publish events.
3. Accept duplication of read data. A service may keep a local copy of reference data updated from events, with a defined staleness limit.
4. Plan reporting separately: stream events or change data capture into an analytics store rather than joining across service databases.

## Phase 4: Choose communication styles

| Need | Style |
|------|-------|
| Caller needs an answer to continue | Synchronous request and response (HTTP/JSON, gRPC) |
| Something happened that others may react to | Asynchronous events on a broker |
| Work that can happen later | Queue with workers |
| Many consumers need the same query | API gateway or backend-for-frontend aggregation |

For each synchronous call set a timeout shorter than the caller's own timeout, bounded retries with exponential backoff and jitter, a circuit breaker and a fallback. Make writes idempotent with a request key, because retries and redelivery will happen.

Version contracts. Add fields compatibly, deprecate before removing, and run consumer-driven contract tests in CI.

## Phase 5: Manage consistency

1. Avoid distributed transactions. Design operations that span services as sagas, a sequence of local transactions with a compensating action for each step.
2. Use the outbox pattern so a state change and its event are committed atomically, then published reliably.
3. Make consumers idempotent and tolerant of out-of-order or duplicate events.
4. Define in the business terms what a user sees while a saga is incomplete.

## Phase 6: Build the platform floor

Do this before the second service, not after the tenth.

1. A standard build and deploy pipeline with automated tests and rollback.
2. Health and readiness endpoints, and resource limits.
3. Structured logs with a correlation id, metrics for latency, traffic, errors and saturation, and distributed tracing across calls.
4. Service discovery or an ingress layer, secrets management and per-service identities with least privilege.
5. A service catalog with owner, on-call contact, API docs and dependencies.

## Phase 7: Migrate incrementally

1. Pick a first candidate with clear boundaries and low coupling.
2. Place a routing layer in front of the monolith, extract the capability behind the same interface, and shift traffic gradually while comparing results.
3. Move the data last, using dual writes or change data capture with verification, then remove the old code path.
4. Repeat only after the first extraction is stable and the team has measured the gain.

## Success Criteria

- The decision to split is documented with the problem it solves.
- Each service has an owning team, its own data store and a versioned contract.
- A single service can be deployed on its own, and contract tests run in CI.
- A trace shows one request across every service it touches.
- Fault injection or a dependency outage shows graceful degradation, not a cascade.
- Distributed operations have defined compensation and are idempotent.

## Common Pitfalls

- A distributed monolith: lockstep releases, shared libraries carrying business logic and deep synchronous chains.
- Sharing a database "temporarily" and never stopping.
- Too many tiny services, each needing its own pipeline, alerts and on-call knowledge.
- Treating the network as reliable: no timeouts, unbounded retries causing retry storms.
- Breaking API changes released without consumer awareness.
- Expecting to debug without tracing and correlation ids.
- Starting with microservices before the domain is understood, which fixes wrong boundaries in network calls.

## Related

Pair with an API design workflow for contracts, and with disaster recovery and observability workflows for the platform floor.

## Deliverables

- An architecture decision record for the split, including alternatives considered.
- A context map with services, owners, data stores and the dependency direction between them.
- API and event contracts with versions and consumer tests.
- The platform checklist with each item marked done or planned.
- An extraction plan with traffic shifting steps and a rollback for each.