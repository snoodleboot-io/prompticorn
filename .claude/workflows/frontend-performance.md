<!-- prompticorn: unit=agent/performance layer=builtin version=0.0.0-dev.0 digest=24802a172d6e4aadd23b6f2a926292bcf12f76142ff3bf91152af6a1f87d33b5 -->
## Purpose

Improve what users feel: how soon content appears, how soon it responds to input, and whether it stays still while loading. Every step is driven by a measurement, and every change is verified by measuring again.

## When to Use This Workflow

- Users or analytics report slow loads or janky interaction.
- A page fails a Core Web Vitals threshold.
- A feature is about to add significant JavaScript, images or third-party scripts.
- Bundle size or build output grew without anyone deciding it should.

## Phase 1: Define what "fast" means

1. Choose the metrics that map to user experience.
   - Loading: Largest Contentful Paint (LCP) and Time to First Byte.
   - Responsiveness: Interaction to Next Paint (INP) and Total Blocking Time in the lab.
   - Stability: Cumulative Layout Shift (CLS).
   - Weight: JavaScript, CSS and image bytes per route.
2. Set a budget for each from competitor data or the published "good" thresholds, for the key routes, not the whole site.
3. Fix the test conditions: a mid-range mobile CPU throttle, a slow 4G network profile, a cold cache and a warm cache run. Use the same conditions every time.

## Phase 2: Baseline

1. Run a lab audit (Lighthouse, WebPageTest or your browser's performance panel) at least three times per route and take the median.
2. If you collect real-user monitoring, read the 75th percentile per metric, split by device class. Lab and field disagree often, and field wins.
3. Save the reports. A fix that has no "before" is an anecdote.

## Phase 3: Diagnose

Work from the network inward.

1. **Network waterfall.** Look for a slow first byte, long request chains, render-blocking CSS or scripts, unoptimized images, missing compression and missing cache headers.
2. **Bundle composition.** Run your bundler's analyzer (webpack-bundle-analyzer, rollup-plugin-visualizer, source-map-explorer or the equivalent). Find duplicate packages, whole-library imports of a single function and code that only one route uses.
3. **Main thread.** Record a profile of load and of the slowest interaction. Look for long tasks (over 50 ms), expensive scripting, forced layout and heavy hydration.
4. **Rendering.** Check what the LCP element is and when its resource is discovered. Check which elements shift and why (images without dimensions, late fonts, injected banners).
5. Write down the top three costs in order. Ignore the rest until those are fixed.

## Phase 4: Fix, one change at a time

Match the fix to the diagnosis.

| Symptom | Typical fixes |
|---------|---------------|
| Large JavaScript | Code-split by route, lazy-load below-the-fold components, drop or replace heavy dependencies, enable tree shaking, remove dead code |
| Slow LCP | Preload the LCP image or font, serve responsive modern image formats, use a CDN, remove render-blocking resources, server-render or pre-render critical content |
| Long tasks or poor INP | Break up work, debounce handlers, move computation to a worker, virtualize long lists, avoid re-rendering unchanged components |
| Layout shift | Set width and height or aspect-ratio on media, reserve space for ads and embeds, use font-display with matched fallback metrics |
| Slow repeat visits | Fingerprint assets and cache them long, use a service worker only if you can manage its invalidation |
| Third parties | Load async or on interaction, self-host, or remove tags nobody uses |

Rules for each change:
- Make it alone, so the effect is attributable.
- Keep behavior identical. Run the project's test suite and a manual check of the affected page.
- Do not add a dependency to fix a performance issue unless its cost is measured too.

## Phase 5: Verify

1. Re-run the same audit under the same conditions, the same number of times.
2. Compare each metric to the baseline and to its budget. Keep the change only if it helped.
3. Check that accessibility and visual output did not regress, for example that lazy-loaded content is still reachable and focus order is intact.
4. After release, compare real-user data a week later, since lab gains do not always reach the field.

## Phase 6: Prevent regression

1. Encode budgets in CI: a bundle-size limit per route, a Lighthouse CI assertion, or your bundler's size check.
2. Fail the build or comment on the pull request when a budget is exceeded.
3. Add real-user monitoring and alert on a 75th percentile that crosses its threshold.
4. Record in the repository what was changed and why, so a later cleanup does not undo it.

## Success Criteria

- Baseline and post-change numbers exist for each metric on the same device and network profile.
- Each key route meets its budget, or an accepted exception is written down.
- Budgets run in CI and have failed at least once on a deliberate test.
- Real-user data confirms the lab improvement.
- Tests pass and no accessibility or visual regression was introduced.

## Common Pitfalls

- Testing on a fast machine and network, then shipping to slow phones.
- Chasing a Lighthouse score instead of the metric users feel.
- Lazy-loading or deferring the very element that is the LCP.
- Shipping a large image carousel or analytics suite for a minor feature.
- Making several changes at once, so nobody knows which one helped.
- Optimizing the median and ignoring the slowest users.
- Caching without fingerprinted filenames, which either serves stale files or defeats the cache.

## Deliverables

- A table of metric, budget, baseline and result per key route.
- The profiles or reports behind each number, saved with the commit they describe.
- The CI configuration that enforces the budgets.
- A short note of what was tried and rejected, so the work is not repeated.
- A list of remaining items ranked by expected user impact.