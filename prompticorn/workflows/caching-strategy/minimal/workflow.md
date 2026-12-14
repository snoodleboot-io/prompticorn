---
name: "caching-strategy"
description: Implement effective caching layers
---

## Purpose

Add caching where measurement shows it pays, with an invalidation story you can state in one sentence.

## Steps

1. **Measure first.** Find the slow or expensive reads (latency percentiles, query cost, origin load) and their repeat rate.
2. **Choose the layer.** Browser or CDN for public static and cacheable responses, an application cache for computed or fetched data, a database or query cache for hot queries.
3. **Define the key.** Include everything that changes the result: identity or tenant, parameters, locale, version.
4. **Set freshness.** Pick a TTL from how stale users can tolerate, then add event-based invalidation for data that must update promptly.
5. **Pick the pattern.** Cache-aside by default; write-through or write-behind only with a clear need.
6. **Handle failure.** Cache down means falling back to the source; protect the source from stampedes with request coalescing and TTL jitter.
7. **Observe.** Track hit rate, evictions, latency, and memory.

## Success Criteria

- Hit rate and latency improvement are measured against the pre-cache baseline.
- The system works, more slowly, with the cache empty or unavailable.
- A write is visible to readers within the stated staleness bound.
- No response is served to the wrong user or tenant.

## Pitfalls

- Caching personalized data under a shared key.
- Adding a cache before knowing the bottleneck.
- Invalidation by hope: no TTL and no purge path.
- Thundering herd when a hot key expires.
