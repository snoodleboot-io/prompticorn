<!-- prompticorn: unit=agent/frontend layer=builtin version=0.0.0-dev.0 digest=e1ce48354dd8aa26470860ad67bf15ed7e4982889d3c66b4f1936f4556b7a1ca -->
## Purpose

Responsive design means one codebase whose layout, content priority and interaction adapt to the viewport, input device and user settings. It covers more than screen width: text size, orientation, pointer type, reduced motion and slow networks all matter.

## When to Use This Workflow

- Building a new page or component.
- Adapting a desktop-only interface.
- Fixing reports of broken layouts on phones, tablets or ultra-wide screens.
- Auditing a design system's components for flexibility.

## Phase 1: Define the supported range

1. Record the narrowest width you must support (commonly 320 CSS px) and the widest you will design for, with a max content width beyond that.
2. Pull real device and viewport distributions from analytics, so effort follows users.
3. List the other variables to support: touch, mouse, keyboard and screen reader use; portrait and landscape; browser zoom and larger default font size; dark mode and reduced motion preferences.
4. Decide the browsers in scope and check support for the layout features you plan to use, such as container queries, `clamp()` and subgrid, with a fallback where needed.

## Phase 2: Plan content priority

1. For each page, rank content and actions by importance. On a small screen the top of that list is what the user gets first.
2. Decide how each major block transforms: stacks, collapses into a disclosure, moves into a drawer or becomes a different component such as a table turned into cards.
3. Keep content equivalent. If something matters, it must be reachable at every size, even if reorganized.

## Phase 3: Build mobile-first

1. Write base styles for the smallest layout with no media queries: a single flowing column, readable type and generous spacing.
2. Add rules for wider viewports with `min-width` queries, layering enhancements on top of the base.
3. Use layout primitives that adapt without queries.
   - Grid with `repeat(auto-fit, minmax(<min>, 1fr))` for card grids.
   - Flexbox with wrapping for toolbars and rows.
   - `clamp()` for fluid type and spacing.
   - `max-width: 100%` for media, and `aspect-ratio` to hold space.
4. Use relative units (rem, em, %, ch for line length) rather than pixel widths. Keep body lines around 45 to 80 characters.
5. Use container queries for reusable components so they respond to the space they are given, not to the page.
6. Avoid fixed heights on text containers and avoid absolute positioning for layout flow.

## Phase 4: Choose breakpoints from the content

1. Open the page at the base width and widen it slowly.
2. Where the layout stops working (a line too long, a column too narrow, an overlap), add a breakpoint and fix it there.
3. Keep the list short and named by purpose in tokens or variables, not by device.
4. Check the widths in between breakpoints. Most bugs are found at awkward sizes like 600, 900 or 1100.

## Phase 5: Adapt interaction and media

1. Touch targets at least 44 by 44 CSS px, or 24 minimum with spacing per accessibility guidance, and spaced to avoid mis-taps.
2. No functionality that exists only on hover. Provide a tap or focus equivalent.
3. Keep keyboard focus visible and logical when menus collapse or panels reorder. Visual order and source order should match.
4. Use `srcset` and `sizes` for responsive images, modern formats, and width and height attributes to prevent layout shift. Lazy-load images below the fold.
5. Make tables, code blocks and maps scroll within their own container or restructure, instead of widening the page.
6. Respect user preferences: `prefers-reduced-motion`, `prefers-color-scheme` and `prefers-contrast`.
7. Set the viewport meta tag, and never block user zoom.

## Phase 6: Test

1. Resize through the full range in browser developer tools, including both orientations.
2. Test on real devices: at least one small phone, one large phone or tablet, and a desktop with a large window. Emulators miss touch behavior, browser toolbar resizing and rendering differences.
3. Set browser text size to large and zoom to 200 percent. Content must reflow without clipping or horizontal scroll.
4. Test with a keyboard and a screen reader at small and large sizes.
5. Add visual regression screenshots at the key widths to CI so layout breaks are caught on review.
6. Test with long text, such as translated strings or user names, and with empty and error states.

## Success Criteria

- No unintended horizontal scroll from 320 CSS px upward, and no clipped or overlapping content at any width tested.
- Every function and content item is reachable at every supported size.
- Layout survives 200 percent zoom, large text, landscape and long strings.
- Touch targets meet size guidance and nothing depends on hover.
- Images use appropriate sources and dimensions with no layout shift.
- Visual checks at key widths run automatically.

## Common Pitfalls

- Desktop-first CSS that is overridden down at every breakpoint, producing long and fragile rules.
- Breakpoints named after devices.
- Hiding features on mobile, creating a second-class experience.
- Fixed heights, fixed widths and viewport-height units that break with the on-screen keyboard or browser chrome.
- Images that are huge on mobile because one source is served to all.
- Verifying only the default text size and language.
- Disabling pinch-zoom to "fix" a layout problem.

## Related

Pair with an accessibility workflow for focus order, contrast and screen reader checks, and with frontend performance for image and asset delivery.

## Deliverables

- The list of supported viewports, input types and preferences.
- Named breakpoint and spacing tokens, each with a one-line reason.
- Screenshots or visual regression baselines at the key widths.
- A short checklist of the manual device checks that were performed.
- Known limitations, such as unsupported browsers or widths, stated plainly.