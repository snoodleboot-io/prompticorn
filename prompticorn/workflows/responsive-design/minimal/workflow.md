---
name: "responsive-design"
description: Build responsive user interfaces
---

## Purpose

Make an interface usable and readable on every screen size, input method and zoom level, not just the one it was designed on.

## Steps

1. **List the contexts.** Pick the smallest and largest viewports you support, plus touch versus pointer, orientation and text zoom up to 200 percent. Use analytics for real device sizes if you have them.
2. **Start from the smallest layout.** Build the single-column version first, then add layout at the widths where the content breaks, not at named device sizes.
3. **Use flexible units.** Prefer relative units, fluid type, grid or flex layout with wrapping and `minmax`, and max-width on media. Avoid fixed pixel widths on containers.
4. **Choose breakpoints from content.** Resize slowly and add a breakpoint where a line gets too long, a column too narrow or an element collides. Use container queries for components that live in different-width slots.
5. **Adapt interaction.** Touch targets of about 44 by 44 px, no hover-only functionality, visible focus, and navigation that collapses sensibly.
6. **Serve the right media.** Responsive images with `srcset` and `sizes`, explicit dimensions, and lazy loading below the fold.
7. **Test.** Check every breakpoint and in between in a browser's device mode, on at least one real phone and tablet, at 200 percent zoom and in both orientations.

## Success Criteria

- No horizontal scrolling at any width from 320 CSS px up, except for deliberately scrollable regions.
- All content and functions are reachable at every supported size, with text readable without zooming.
- Touch targets are large enough and spaced, and nothing depends on hover.
- Layout holds at 200 percent text zoom and in landscape.
- Images are sized appropriately and cause no layout shift.

## Pitfalls

- Breakpoints chosen by device model, which is out of date by next season.
- Hiding content on small screens instead of reorganizing it.
- Disabling zoom with a restrictive viewport setting.
- Testing only in an emulator, which misses real touch, keyboard and browser-chrome behavior.
- Fixed heights that clip text when the font is larger or the language is longer.
