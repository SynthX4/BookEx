# Task: Theme preference icons

Status: complete
Owner / branch: Codex / feat/dark-theme

## Goal
Show a sun for Light, a crescent moon for Dark, and a combined sun/moon for System
in the existing masthead theme toggle.

## Relevant context
- Shared `includes/theme_picker.html` contains inline SVG icons.
- `frontend/src/theme.ts` updates icon visibility, accessible name, and tooltip
  alongside the selected preference. No dependencies or configuration changes.
- System's icon reflects the preference while the page follows OS appearance.

## Acceptance criteria
- [x] Exactly one icon matches the selected preference.
- [x] Icon and accessible label stay correct after reload and OS changes.
- [x] Existing keyboard, storage fallback, and no-JS behavior is preserved.

## Verification
From the repository root, December 1, 2026; Python commands use
`source /home/lzavala/anaconda3/bin/activate`:
- `npm --prefix frontend run build` — passed, including TypeScript checking.
- `python manage.py check` — passed, zero issues.
- `python manage.py test` — passed, 50 server cases; two opt-in browser cases skipped.
- `BOOKEX_BROWSER_TESTS=1 python manage.py test bookMng.tests.PatternFlyBrowserTests`
  — both Chrome cases passed with approved execution for browser/local sockets.
  Added icon visibility and label/tooltip assertions to existing preference,
  reload, OS matching, and storage failure scenarios.
- `git diff --check` — passed.

## Handoff
[Short handoff](../handoffs/theme-icons.md).
