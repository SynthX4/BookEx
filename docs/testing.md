# Testing

Run commands from the stated working directory. The dated results below were
retained from the original README; they are historical evidence, not a fresh run
or a current test count. Consult the test files for present coverage.

## Checks

From `frontend/`:

```bash
npm run typecheck
npm run build
```

From the repository root, with the Python environment activated:

```bash
python manage.py check
python manage.py test
python manage.py findstatic dist/main.js dist/main.css --verbosity 2
```

As of November 8, 2026, build/typecheck and Django checks pass. Twenty-six Django
regression tests cover login/`next`, anonymous messaging/My Books redirects,
owner-filtered My Books, sidebar navigation from nested routes and invalid compose
responses, invalid credentials, protected posting, linked validation errors/escaping,
CSRF rejection, and upload/success with isolated storage. Two opt-in Chrome checks exercise actual native Enter-key submission,
password input, invalid forms, upload, responsive book tables, messaging, and success
with page JavaScript enabled and disabled. These checks passed; the rest of the application
still needs regression and accessibility coverage.

Build first, then run browser checks from the root:

```bash
BOOKEX_BROWSER_TESTS=1 python manage.py test bookMng.tests.PatternFlyBrowserTests
```

Prerequisites are Node and Chrome/Chromium. The test runner discovers
`google-chrome` or `chromium`; set `CHROME_BIN` to another executable path if
needed. It uses Django's temporary live server/database, temporary uploads, and
a temporary headless browser profile. Local sockets and browser execution must
be permitted. No Playwright dependency or running development server is required.
Default `python manage.py test` skips these two browser cases; it still runs the
26 server regression cases, including the messaging coverage described above.

To try the prototype manually, run Django and visit `/login/?next=/postbook`.
Submit empty fields to see native browser popovers such as “Please fill out this
field.” These checks use Django's rendered `required`, input type, and numeric
step attributes; they work without JavaScript and block the POST. The exact
message depends on the browser and its language. PatternFly error borders appear
for client-invalid fields after interaction and clear when their values are valid;
untouched controls stay neutral. See MDN's
[constraint-validation guide](https://developer.mozilla.org/en-US/docs/Learn_web_development/Extensions/Forms/Form_validation).

Next, submit filled-in but incorrect credentials to see Django's server-rendered
error alert. After login, try a malformed book URL, a price with more than two
decimal places, or an omitted file, then correct them and submit with Enter.
Django still validates every request: browser constraints can be bypassed and do
not replace authentication or server validation. Server-returned error messages
remain visible until the next response. Passwords are not echoed back on error;
browsers require reselecting a file after a failed POST. Browser tests cover both
native POST blocking and a deliberate client-validation bypass to verify server
errors, with page JavaScript enabled and disabled.

Static collection was also verified locally, including matching bundles and
Django admin CSS. Run `collectstatic` again after changes intended for deployment.
Production static-server configuration and full application journeys remain
unverified.

## Account dropdown and theme checks

The opt-in Chrome command above checks keyboard access to account actions,
including guest login, My Books, Favorites, and logout with JavaScript disabled.
The cart flow covers add, the In Cart link, the primary navigation badge, native
quantity validation, update, remove, and the read-only demo checkout with
JavaScript enabled and disabled. The command also
checks system light/dark emulation, live OS
changes, manual overrides, actual reload persistence, returning to System,
invalid preferences, blocked storage, keyboard opening/selection, Escape focus
restoration, and outside-click/focus dismissal. It blocks the main bundle for one navigation to verify the early theme bootstrap works
independently. The server tests check bootstrap ordering before the stylesheet.

`frontend/tests/theme.mjs`, called by `forms.mjs`, samples cards, navigation,
inputs, table text and links, and account controls in both themes. It checks
sampled text contrast of at least 4.5:1 after PatternFly transitions settle and
checks visible focus. It also checks panel visibility, control hit testing, and
page overflow at 320/360/768/1280px.
Light/dark form/table screenshots are written to the system temporary directory
as `bookex-theme-{form,table}-{light,dark}.png` for visual review.

To check manually, use the browser's rendering tools to emulate
`prefers-color-scheme` (or change the OS appearance):

1. With `bookex-theme` removed from localStorage, reload and open the account
   dropdown. Confirm System is selected and the appearance matches the OS.
   Change the OS while the page is open and confirm the appearance follows it.
2. Select Light or Dark, change the OS again, and confirm the explicit choice wins.
   Refresh and follow a link; the chosen theme should remain.
3. Select System again and confirm OS matching resumes. Check keyboard focus,
   navigation, forms, and book tables at desktop/mobile widths in both themes.
