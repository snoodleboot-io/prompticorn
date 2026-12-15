<!-- prompticorn: unit=agent/frontend layer=builtin version=0.0.0-dev.0 digest=25e1fe8f7b60642b6548e9372446a508bd6165d5715c8686bc0f3c687f0475dc -->
## Purpose

Most state bugs come from the same place: state with no clear owner, stored in several places, or changed in ways nobody can trace. This workflow decides where each kind of state should live and how it changes, in any UI framework or architecture.

## When to Use This Workflow

- Starting a new application or a major feature with shared data.
- Components pass props through many layers, or two views show different values for the same thing.
- Choosing or replacing a state library.
- Debugging stale data, flicker, double fetches or "it works after refresh" bugs.

## Phase 1: Inventory and classify state

List what the application remembers, then label each item.

| Kind | Examples | Usual home |
|------|----------|-----------|
| Server state | Lists, records, user profile fetched from an API | A data-fetching and caching layer |
| URL state | Current page, filters, sort, selected id | The route and query string |
| UI state | Modal open, hovered item, tab, draft input | Local component state |
| Shared client state | Theme, auth session, cart before checkout | A small store or context |
| Derived state | Counts, filtered lists, validity flags | Computed from the above |
| Persistent state | Preferences, offline drafts | Local storage or a database with a schema version |

Most applications find that the bulk of their "global state" is server state. Moving it to a cache layer removes much of the store.

## Phase 2: Choose a home for each piece

Apply these rules in order.

1. If only one component uses it, keep it local.
2. If a few nearby components use it, lift it to their closest common ancestor.
3. If it should survive reload or be shareable, put it in the URL.
4. If it comes from a server, use a cache keyed by the request, with a staleness policy.
5. If many distant components need it and it changes through client actions, use a store, scoped as narrowly as practical.
6. If it can be computed, compute it, memoizing only when a measurement shows a cost.

Record the decision for each shared piece: owner, readers, writers.

## Phase 3: Model the state

1. Use a shape that cannot express invalid states. Replace flags such as `isLoading`, `isError` and `data` with one status field (idle, loading, success, error) or a tagged union.
2. For flows with steps, such as checkout or wizards, define states and the allowed transitions explicitly, as a state machine, and reject others.
3. Normalize related collections by id when records appear in several places, so an update happens once.
4. Keep state serializable (plain data, no functions or class instances), which makes persistence, logging and time-travel debugging possible.
5. Treat state as immutable. Produce new values on change so that change detection and history work.

## Phase 4: Define updates

1. Funnel every change through a small set of named operations (actions, events, reducers, setters). Avoid writing to shared state from arbitrary places.
2. Keep operations pure where you can: given the same state and event, the same result. Put side effects (network, storage, timers) in a clearly separate layer.
3. For server writes, choose between waiting for confirmation and optimistic updates. For optimistic updates, store the previous value, roll back on failure, and refetch to reconcile.
4. Handle races. Cancel or ignore stale requests so a slow earlier response cannot overwrite a newer one, and debounce inputs that trigger fetches.
5. Invalidate on mutation: after a write, mark the related cache entries stale so views update.

## Phase 5: Handle the edges

1. Design for loading, empty, error and partially loaded states of every screen, not only the loaded one.
2. Decide the lifetime of cached data: when to refetch (on focus, interval, mutation) and when to discard (on logout, on tenant switch).
3. If state is persisted, version it and write migrations so old stored data does not crash a new release.
4. Do not store secrets in client persistence, and clear user state on logout.
5. For multi-tab or multi-device use, decide how changes propagate (storage events, subscriptions, server push) or accept and document the lag.

## Phase 6: Test and observe

1. Unit-test transitions and reducers without a UI: given a state and an event, assert the new state.
2. Test components with the loading, error, empty and loaded variants, and with a slow-then-fast response ordering.
3. Test that URL changes restore the right view and that reload preserves what should persist.
4. Add development tooling that logs transitions, so a bug can be replayed from the sequence of events.
5. Measure re-renders or updates on busy screens and narrow subscriptions only where it matters.

## Success Criteria

- Every shared piece of state has a recorded owner, and no value is stored in two places.
- Server data goes through one cache layer with defined invalidation.
- Navigable state lives in the URL and reload restores the expected view.
- Status is a single field or union, with no contradictory combinations.
- Transitions have tests that include failure and out-of-order responses.
- Persisted state carries a version and a migration path.

## Common Pitfalls

- Reaching for a global store first, then passing everything through it.
- Hand-written fetch, copy, stale-cache logic repeated per screen.
- Storing derived values, which later disagree with their source.
- Mutating nested objects in place, so updates are missed or history is lost.
- Effects that set state which triggers the same effect, producing loops.
- Optimistic updates with no rollback.
- Keeping form drafts in global state long after the form is closed.

## Related

Pair with an API design workflow for the contracts the server cache depends on, and with testing strategy for how to cover transitions.