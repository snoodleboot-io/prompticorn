<!-- prompticorn: unit=agent/performance layer=builtin version=0.0.0-dev.0 digest=5fcf45428c795fefd9eb70084af80328592432c1d3411b353e65c659668c9f6f -->
## Purpose

A cache trades correctness for speed. The work is deciding how much staleness is acceptable, where to place the cache, and how entries die. This workflow gets a cache in place that is measurable, safe, and recoverable.

## When to Use This Workflow

- A read path is too slow or too costly for the load
- Origin or database load is dominated by repeated reads
- Introducing a CDN, shared cache service, or in-process cache
- Diagnosing stale data or cache-related incidents

## Step 1: Establish the need with data

1. Identify the targets: endpoints or queries by p95/p99 latency, call volume, and cost.
2. Estimate the repeat rate: what fraction of requests ask for data already requested recently? A low repeat rate means a cache will not help.
3. Record the baseline: latency, origin load, and error rate. You will compare against it.
4. Consider alternatives first: an index, a query fix, or a precomputed table may remove the need.

## Step 2: Classify the data

For each candidate, answer:

| Question | Why it matters |
|----------|----------------|
| Is it the same for every user? | Shared entries are safe and efficient; per-user entries multiply memory and risk leaks |
| How often does it change, and who changes it? | Drives TTL and invalidation design |
| What does serving stale data cost? | Defines the staleness budget |
| How big is each entry and how many are there? | Sets memory and eviction needs |
| How expensive is a miss? | Determines stampede protection need |

## Step 3: Choose the layer

- **Client and CDN:** public, identical responses. Control with Cache-Control, ETag or Last-Modified, and surrogate keys for purge. Use `private` or `no-store` for personalized or sensitive responses.
- **Application in-process:** very fast, small hot sets, but each instance holds its own copy and invalidation does not propagate.
- **Shared cache service:** one copy for all instances, survives deploys, but adds a network hop and a dependency.
- **Database or materialized layer:** precomputed aggregates and read replicas for query-shaped reads.

Combine layers when useful, and record who owns freshness at each one.

## Step 4: Design keys and values

- Key = namespace + entity + every input that affects the output (tenant, user or role if the result varies, parameters, locale, schema version).
- Include a version component so a deploy that changes the value shape can roll over cleanly.
- Keep values small and serializable in a stable format; avoid caching mutable objects by reference.
- Never cache authorization decisions longer than the permission-change latency you can accept.

## Step 5: Choose the read/write pattern

- **Cache-aside:** read cache, on miss load from source and store. Simple and the usual default.
- **Read-through:** the cache layer loads on miss; fewer places to get it wrong.
- **Write-through:** write to the cache and source together; reads stay fresh, writes slower.
- **Write-behind:** buffer writes to the source; fast but risks loss on failure, so use only where loss is tolerable.
- Negative caching: cache "not found" briefly to absorb repeated misses.

## Step 6: Define expiry and invalidation

1. Give every entry a TTL, even if you also invalidate. It bounds the damage of a missed purge.
2. Add jitter so many keys do not expire together.
3. On writes, delete (rather than update) the affected keys, or publish an invalidation event for other instances and layers.
4. Use stale-while-revalidate where serving slightly old data during refresh is acceptable.
5. Document, per cache, the staleness bound a reader can observe.

## Step 7: Protect against failure modes

- **Stampede:** coalesce concurrent misses for a key so one request reloads; use locks or single-flight, and a short lock timeout.
- **Cache outage:** timeouts and circuit breakers; fall back to the source at a throttled rate so the source does not collapse.
- **Cold start:** warm hot keys before shifting traffic, or ramp traffic.
- **Memory pressure:** set a max size and an eviction policy (LRU or LFU) suited to your access pattern.
- **Poisoning:** do not cache error responses with long TTLs.

## Step 8: Verify and observe

1. Test that behavior is correct with the cache empty, full, and down.
2. Test invalidation: write, then read, and confirm the update is visible within the bound.
3. Test isolation: two users or tenants never receive each other's entries.
4. Monitor hit ratio, miss latency, evictions, memory, and the age of served entries; alert on sudden drops in hit ratio.
5. Compare to the Step 1 baseline and keep the cache only if it earns its complexity.

## Success Criteria

- [ ] Improvement over the recorded baseline is shown with numbers
- [ ] Each cache has a documented key, TTL, invalidation path, and staleness bound
- [ ] Tests confirm correctness with the cache empty and unavailable
- [ ] Cross-user and cross-tenant leakage tests pass
- [ ] Hit ratio, evictions, and memory are on a dashboard with an alert

## Common Pitfalls

- Caching before profiling, then caching the wrong thing.
- Keys that omit a varying input, serving one user's data to another.
- Relying on invalidation alone with no TTL.
- Synchronized expiry causing load spikes.
- Treating the cache as a source of truth.
- Layered caches with no owner for freshness, producing unexplainable stale reads.

## Related Workflows

- database-selection for choosing storage with built-in read scaling
- api-design for HTTP cache semantics in contracts
- performance for finding the bottleneck first