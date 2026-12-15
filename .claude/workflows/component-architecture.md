<!-- prompticorn: unit=agent/frontend layer=builtin version=0.0.0-dev.0 digest=5816792086a7b749348495170b397aa7ef414caa027ba327fb1595facf06798b -->
## Purpose

Component architecture decides what the parts of a system are, what each is responsible for, and how they depend on one another. Good boundaries make change cheap and local; poor ones make every change a negotiation. The guidance applies to modules in a monolith, packages in a library, UI components, or services.

## When to Use This Workflow

- Designing a new system or major subsystem
- Untangling a codebase where changes ripple unpredictably
- Deciding whether and where to split a monolith
- Reviewing a proposed structure before implementation

## Step 1: Gather the design drivers

1. Rank the quality attributes that matter here: changeability, performance, availability, security, testability, deployability.
2. Identify the teams and their ownership; boundaries tend to follow communication lines.
3. List the known volatile areas (pricing rules, integrations, UI flows) and the stable core.
4. Note scale expectations and any hard constraints (platform, regulation, existing systems).

## Step 2: Discover candidate components

- Start from the domain: name the nouns and verbs of the business and cluster behavior that changes together (cohesion) and is rarely touched by others (low coupling).
- Use change history if the code exists: files that change together in commits belong together; files whose changes are independent can be separated.
- Look for different rates and reasons of change, different owners, and different scaling or security needs as split signals.
- Prefer bounded contexts or vertical slices over horizontal layers, so a feature lives mostly inside one component.

## Step 3: Specify each component

For each candidate write:

1. **Responsibility:** one sentence, with no "and".
2. **Owned data:** the state only this component writes.
3. **Public interface:** operations, events published, events consumed.
4. **Dependencies:** which other components it may call.
5. **Non-functional needs:** latency, availability, who may call it.

If a description needs more than a short paragraph, the component is probably doing too much.

## Step 4: Set dependency rules

- Dependencies point from volatile to stable, and from details toward abstractions; define interfaces where the consumer needs them.
- No cycles. Break one by extracting the shared concept into its own component or inverting a dependency with an interface or event.
- Other components may use only the public interface; internals are private by language visibility or package rules.
- Each component owns its data. Others read it through the interface, not by querying its tables.
- Keep shared code small, stable, and free of business rules; resist a catch-all "common" module.

## Step 5: Define the contracts

- Choose the interaction style per boundary: in-process calls, synchronous API, or asynchronous events. Use events when the caller does not need an immediate answer and consumers vary.
- Make contracts explicit and typed (interfaces, schemas, protobuf, OpenAPI) and version those that cross team boundaries.
- For UI components: define props or inputs, outputs or events, and slots; keep them presentational where possible and push state to the edges.
- Decide failure behavior: timeouts, retries, and what a component does when a dependency is down.

## Step 6: Validate with a thin slice

1. Pick a representative scenario that touches three or more components, ideally the riskiest.
2. Implement it end to end with minimal logic.
3. Run it as the tests would: can each component be tested alone with a fake of its neighbors?
4. Walk through two plausible future changes and count the components each would touch.
5. Adjust boundaries now; they are cheap to move before real code lands.

## Step 7: Enforce the structure

- Add automated dependency rules (architecture tests, import linters, module boundary checks, build graph restrictions) to CI.
- Track coupling signals: cyclic dependencies, fan-in on shared modules, and changes spanning many components.
- Document each major decision in a short record: context, options, choice, consequences.

## Step 8: Plan evolution

- Start with modules in one deployable. Extract a component to a separate service only when scale, isolation, or team independence justifies the operational cost.
- When extracting, first make the boundary clean in-process, then move it.
- Review the structure periodically against the drivers; boundaries drift.

## Success Criteria

- [ ] Each component has a one-sentence responsibility, an owner, and a documented interface
- [ ] The dependency graph is acyclic, checked automatically in CI
- [ ] Each component's tests run without starting its neighbors
- [ ] No component reads another component's private data store
- [ ] Two sample change scenarios touch the expected number of components
- [ ] Major decisions are recorded with their rationale

## Common Pitfalls

- Layer-first decomposition that spreads each feature across every layer.
- Anemic "manager" components with no real responsibility.
- Shared database as hidden integration, defeating ownership.
- A catch-all utilities module that everything imports and nobody owns.
- Premature microservices: network boundaries before understanding the domain.
- Over-fine granularity, so each change needs coordination across many tiny parts.

## Related Workflows

- microservices-architecture for splitting into services
- state-management for UI component state placement
- api-design for contracts at service boundaries