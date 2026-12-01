# Task: Icon theme dropdown

Status: complete
Owner / branch: Codex / feat/dark-theme

## Goal
Replace the masthead theme select with a sun icon and dropdown resembling the
PatternFly website reference, retaining System/Light/Dark preference behavior.

## Relevant context
- Reuse installed PatternFly 6 MenuToggle, Panel, and ToggleGroup CSS.
- Keep bootstrap, storage key, OS matching, and no-JS fallback behavior.
- Implement in the shared theme include, theme.ts, and shell.css; update existing
  server/browser coverage and theme documentation. No dependencies or migrations.

## Acceptance criteria
- [x] Sun/caret toggle opens a raised Color scheme panel with segmented choices.
- [x] Active choice is highlighted and exposed with aria-pressed.
- [x] Native Enter/Space/Tab operation; Escape returns focus to the toggle.
- [x] Outside click and focus departure dismiss the panel.
- [x] Preference persistence, system matching, and storage failure fallback work.
- [x] Open popup stays visible and within the viewport at 360/768/1280px.

## Verification
Run from the repository root on December 1, 2026:
- Python environment: `source /home/lzavala/anaconda3/bin/activate` (the documented
  `.venv/bin/activate` does not exist in this checkout).
- `npm --prefix frontend run build` — passed, including TypeScript checking.
  An initial boolean typing error for HTMLElement.hidden was corrected.
- `python manage.py check` — passed, zero issues.
- `python manage.py test` — passed, 50 server tests; two browser cases skipped.
- `BOOKEX_BROWSER_TESTS=1 python manage.py test bookMng.tests.PatternFlyBrowserTests`
  — passed, both JS-enabled/disabled cases. Sandbox initially blocked the live
  server socket; reran with approved execution outside the sandbox. Initial Chrome
  run exposed missing Enter text in the test's CDP keyboard simulation; corrected
  the simulation and reran successfully.
- Browser checks cover keyboard interactions/dismissal, saved preferences,
  storage failures, bootstrap, open-popup hit testing and viewport fit, and
  existing form/table contrast and focus checks in light/dark themes.
- Visually reviewed `/tmp/bookex-theme-form-{light,dark}.png` with popup open.
- `git diff --check` — passed. Generated bundles are ignored and not staged.

## Handoff
[Short handoff](../handoffs/theme-dropdown.md).
