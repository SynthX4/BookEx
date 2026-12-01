# Task: System theme and manual preference

Status: complete
branch: feat/dark-theme

## Goal
Implement an automatic system matching for theme. Then a manual selector System/Light/Dark.

## Relevant context
- Apply the theme in base.html before styles render, to avoid a flash.
- Listen for system changes and update the page immediately.
- Set CSS color-scheme so native inputs and scrollbars match.
- Check cards, tables, forms, navigation, and focus indicators in both themes.
- Implemented in `includes/theme_init.html`, `includes/theme_picker.html`,
  `frontend/src/theme.ts`, and `frontend/src/shell.css`, wired through `base.html`
  and the existing frontend entry point. `localStorage` key: `bookex-theme`.
- New visitors use System; a saved Light/Dark preference takes precedence.
  Selecting System resumes live OS matching. Invalid preferences fall back to
  System, and blocked storage does not prevent selection for the current page.

## Sample

```typescript
const preference = window.matchMedia("(prefers-color-scheme:dark)")

const applyTheme = () => {
    document.documentElement.classList.toggle(
        "pf-v6-theme-dark",
        preference.matches
    )
}

applyTheme();
preference.addEventListener("change", applyTheme);
```

## Acceptance criteria
- [x] Page initially has system theme — browser checks emulate both OS settings;
  the bootstrap runs before CSS and resolves correctly with the main bundle blocked.
- [x] Page theme updates if the user updates their system theme — live media-query
  changes update System mode; explicit Light/Dark choices remain in effect.
- [x] A clean simple theme selection toggle is available to manually set the theme
  — labeled native PF-styled System/Light/Dark select in the masthead, keyboard
  operable, with `localStorage` persistence checked across navigation and reload.

## Verification
- Manual Check
  - Navigate to page.
    - It should use system theme
  - Toggle the system theme.
    - The page should update
  - Toggle the theme using the sites theme selection toggle.
    - The theme should toggle
    - Refreshing the page should keep the current theme in place.

Results (November 30, 2026, local time):

- `npm --prefix frontend run build` — strict TypeScript and esbuild passed.
- `python3 manage.py test bookMng.tests.SharedShellTests` — six tests passed,
  including bootstrap ordering before CSS and selector label/options.
- `python3 manage.py check` — passed, zero issues.
- `python3 manage.py test` — 50 server tests passed; two opt-in Chrome tests skipped.
- `BOOKEX_BROWSER_TESTS=1 python3 manage.py test bookMng.tests.PatternFlyBrowserTests`
  — both JS-enabled/disabled Chrome cases passed. Required approved execution
  outside the sandbox for the temporary live server's local socket.
- Browser tests exercise OS matching/changes, manual override, actual refresh,
  returning to System, invalid storage values, blocked reads/writes, and the
  bootstrap with the main bundle blocked. They also verify focus outlines,
  sampled text contrast >= 4.5:1, and no page overflow at 360/768/1280px in both
  themes. Contrast is measured after PatternFly's color transitions settle.
- Visually reviewed captured light/dark login and book-table screenshots under
  `/tmp/bookex-theme-{form,table}-{light,dark}.png`; labels, navigation, forms,
  table stripes, and focus indicators are readable in both appearances.
  OS changes were emulated in Chrome; no physical OS settings were changed.
- `git diff HEAD --check` — passed. Updated documentation and handoff links checked.
- No dependencies or migrations added. With JS disabled, essential server-rendered
  journeys still pass; the selector is hidden and appearance defaults to light.

## Handoff

[Short handoff](../handoffs/system-theme.md). Behavior and manual-check instructions
are documented in [architecture](../../docs/architecture.md#theme-preference) and
[testing](../../docs/testing.md#theme-checks).
