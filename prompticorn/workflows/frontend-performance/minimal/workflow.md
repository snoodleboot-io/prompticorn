---
name: "frontend-performance"
description: Optimize frontend applications
---

## Purpose

Make pages load and respond faster for real users, guided by measurements instead of guesses.

## Steps

1. **Set budgets.** Pick targets for Largest Contentful Paint, Interaction to Next Paint, Cumulative Layout Shift and JavaScript bytes, on a slow-mobile profile.
2. **Measure a baseline.** Use a lab tool (Lighthouse or your browser's performance panel) and real-user data if you collect it. Record numbers before changing anything.
3. **Find the bottleneck.** Check the network waterfall, the bundle analyzer output and a main-thread profile. Name the biggest cost.
4. **Fix one thing at a time.** Typical fixes: split and lazy-load code, remove unused dependencies, compress and resize images, preload the LCP resource, defer third-party scripts, reserve space for late content, cache static assets with fingerprinted names.
5. **Re-measure** with the same tool and profile. Keep the change only if the number improved.
6. **Guard it.** Add the budgets to CI so a regression fails the build.

## Success Criteria

- Baseline and after numbers are recorded for each metric on the same profile.
- Each metric meets its budget, or the remaining gap is documented.
- Bundle size and request count are checked automatically in CI.
- No functional or accessibility regression after the changes.

## Pitfalls

- Optimizing from a fast laptop on fast wifi. Throttle CPU and network.
- Trusting a single lab score. Run several times and compare with real-user data.
- Lazy-loading the element that is the LCP, which makes it slower.
- Adding a library to fix a problem and growing the bundle.
- Fixing the median while the slowest decile of users stays slow.
