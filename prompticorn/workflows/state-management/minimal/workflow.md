---
name: "state-management"
description: Implement effective state management
---

## Purpose

Keep each piece of application state in the right place, with one source of truth and predictable updates.

## Steps

1. **Classify the state.** Sort every piece into one of: server data (fetched, cached), UI state (open panels, form drafts), URL state (filters, selected item), shared client state (session, preferences) or derived values.
2. **Place it as close to use as possible.** Start with local component state. Lift it only to the nearest common parent that needs it. Use a global store only for state many distant parts share.
3. **Treat server data as a cache.** Use a data-fetching layer that handles loading, error, deduplication, invalidation and refetching. Do not copy it into a global store by hand.
4. **Put navigable state in the URL** so reload, back and shared links work.
5. **Derive, do not duplicate.** Compute totals, filtered lists and flags from the source state instead of storing them.
6. **Make updates predictable.** Use small, typed transitions (reducers or actions), keep state serializable and treat it as immutable. Model finite states explicitly instead of several booleans.
7. **Test the transitions** without rendering UI, and test loading, error and empty states.

## Success Criteria

- Each piece of state has one owner and one place it is written.
- No state is stored that can be computed from other state.
- Reloading or sharing a URL restores the view where it should.
- Impossible combinations (loading and error together) cannot be represented.
- Transitions are covered by tests, including failure and race cases.

## Pitfalls

- Putting everything in a global store by default.
- Copying server responses into client state and then fighting stale data.
- Several booleans (`isLoading`, `isError`, `isDone`) that can disagree.
- Mutating state in place, so changes are not detected or are hard to trace.
- Out-of-order responses overwriting newer data.
