---
name: "component-architecture"
description: Design scalable component systems
---

## Purpose

Divide a system into components with clear responsibilities, narrow interfaces, and dependencies that point one way.

## Steps

1. **Collect the drivers.** Change frequency, team ownership, scaling needs, and the quality attributes that matter most.
2. **Find the seams.** Group behavior that changes together and separate what changes for different reasons or at different rates.
3. **Define each component.** One sentence of responsibility, the data it owns, and the public interface it exposes.
4. **Set dependency rules.** Dependencies flow toward stable abstractions; no cycles; internals are not imported across boundaries.
5. **Define contracts.** Typed interfaces, events, or APIs, with versioning for those used across teams.
6. **Prototype the riskiest path.** Build a thin slice through two or three components and test the boundaries.
7. **Enforce.** Add a dependency check to CI so the structure holds.
8. **Record decisions.** Write a short decision record for each major boundary.

## Success Criteria

- A dependency graph of the components has no cycles.
- Each component can be tested without starting the others.
- A representative change touches one component, or a small and predictable set.
- Every component has a named owner.

## Pitfalls

- Splitting by technical layer only, so every feature crosses every component.
- Shared database tables that bypass component interfaces.
- A "common" or "utils" component that everything depends on.
- Distributing into network services before the module boundaries are proven.
