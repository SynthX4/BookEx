# Architecture and shared UI

Django owns application behavior and renders templates; TypeScript adds browser
interactions and esbuild bundles local assets. The PatternFly 6 migration is
complete per maintainer confirmation; historical plans are [archived](archive/patternfly/README.md).

Source paths in this document are relative to the repository root.

## Favorites

Signed-in users can save or remove books using the PatternFly star buttons on
Search, Display Books, My Books, and book detail. **Favorites** in the account
dropdown opens `/favorites/`, a private table with covers, titles, sellers, and
removal buttons. The application has no book-author field, so this MVP displays
sellers. The dropdown provides the link even when the primary navigation uses
custom menu records.

Favorites work without JavaScript. Changes use CSRF-protected POSTs, retain the
current page/search parameters, and affect only the signed-in user's list.
Run `python manage.py migrate` after updating to create the favorites table.

## Shopping cart

Signed-in users add a listing from book detail, Display Books, or search results.
An **In Cart** link replaces the add button for listings already in their cart.
Guests can sign in and return to the book page or search results. **Cart** is in
the primary navigation and shows the total quantity for signed-in users.
Adding starts the quantity at one. Adding the same listing
again keeps its saved quantity. Users can update quantities, remove listings, and
see current prices, line subtotals, total units, and the cart total. Listings without
a lister display “Unavailable.” Users cannot add their own listings. Deleting a
listing removes it from every cart, and a late add shows an availability message.

`CartItem` follows the `Favorite` model's user/book relationship and unique
constraint. Rows belong to an `AUTH_USER_MODEL` account and survive logout and
sign-in on another device. Deleting the user or listing cascades to the cart
rows. Add, update, and remove use CSRF-protected POST forms and work without
JavaScript. Run `python manage.py migrate` to add quantities and timestamps.
Existing rows keep their listings and receive quantity one and the migration time.

`bookMng.cart.get_cart_summary(user)` calculates totals from live listing prices
using `Decimal`. Quantities represent requested units for the demo, with no stock
tracking or reservations. The sign-in-protected **Demo checkout** preview at
`/cart/checkout/` displays those totals with disabled payment and order controls.
It is read-only and collects no payment data.

## Book ratings

Signed-in users can rate a book from 1 to 5 on its detail page. Each user has one
rating per book; submitting again updates that user's existing rating. The page
shows the average, total count, and individual scores. The database enforces the
one-rating-per-user-and-book rule. Run `python manage.py migrate` after updating to
create the ratings table.

## Book comments

Book detail shows comments to every visitor, newest first by creation time
with the comment ID breaking ties. Each comment shows its author and posting
time, plus an edit timestamp after an update.

Signed-in users can post comments of 1 to 2,000 characters after trimming
surrounding whitespace. Only the author can edit or delete a comment through
the comment routes. The forms work without JavaScript and all writes require
CSRF-protected POSTs. Deleting the associated book or author also deletes the
comment. Run `python manage.py migrate` to create the comments table.

## Shared shell

`base.html` includes `includes/navigation.html` and
`includes/account_dropdown.html` on every application page. Child templates supply
`content` and may override `title`; they no longer supply a sidebar block.

The `bookMng.context_processors.navigation` processor supplies `navigation_items`
with `label`, `url`, and `current` fields. Home is always first. About Us links to
the public `/about/` page and appears immediately before Cart. Records resolving
to Home or About Us are replaced by their canonical entries. The processor
resolves named destinations for custom `MainMenu` records in primary key order
and supplies standard destinations when the menu table is empty. Exact paths set
`aria-current="page"` independently of query parameters; a thread marks Inbox with `aria-current="true"`
as its containing section. Other links remain available without current-page styling.

The account dropdown uses Django's `user` and `request` context. It opens from a
PatternFly user icon for visitors and from the avatar and username for signed-in
users. The avatar displays the username's initial and uses a PatternFly color
selected from the account ID, so it stays consistent across visits. Visitors
get Log in and Register. Login links retain the current URL as `next`, except on
authentication pages. Signed-in users get My Books, Favorites, and a CSRF-protected logout
POST returning Home. The native disclosure makes these actions available
without JavaScript. With JavaScript, Escape returns focus to the trigger and
clicking or focusing outside closes the panel. The footer uses the current year.

`frontend/src/shell.css` imports PF6 masthead/navigation component styles and owns
shared layout and focus styling. At widths up to 48rem, the masthead button toggles
the same navigation list using `aria-controls` and `aria-expanded`. Native button
keyboard behavior works, Escape returns focus to the toggle, and resizing preserves
visible focus. Without JavaScript the toggle stays hidden and navigation stays
expanded. The skip link becomes visible on focus and targets the main landmark.

Validation: `npm run build` and `BOOKEX_BROWSER_TESTS=1 python manage.py test`
passed on November 8, 2026 (16 server tests and two Chrome cases). Browser checks
cover skip-link focus, mobile expansion/Escape/resize, active links, logout, and
the existing form/upload journeys with and without JavaScript.

## Theme preference

The account dropdown contains a **Color scheme** control with System, Light, and
Dark buttons on every application page. System is the default and follows
`prefers-color-scheme`, including changes while a page is open. Explicit Light/Dark
choices override the system setting. Preferences are stored under `bookex-theme`
in `localStorage`, persisting across navigation and refreshes in that browser. Selecting System
restores OS matching. This is a browser preference, shared across accounts using
the same browser origin, rather than an account setting.

`includes/theme_init.html` runs in the head before the stylesheet, validates the
stored choice, and applies `pf-v6-theme-dark` to the document root when needed.
`frontend/src/theme.ts` initializes the pressed button states and listens for
changes. Enter or Space opens the account dropdown and Tab reaches each theme
choice. Keep the storage key and resolution rules in both files aligned.
`shell.css` sets native `color-scheme`, page backgrounds, and link colors with PatternFly tokens.
No additional dependency, request, cookie, or migration is needed.

Invalid stored values fall back to System. When storage is unavailable, manual
selection still works for the current page but cannot persist. Without JavaScript
(or if the main bundle fails), the inactive selector stays hidden; essential
Django journeys remain usable. With JavaScript disabled entirely, the site uses
the default light appearance.

## Messaging patterns

Inbox uses PF6 conversation cards and unread badges; thread messages use an
ordered list of PF6 cards with sender names and machine-readable timestamps.
`frontend/src/messaging.css` adds page layout, wrapping, and preserved message
line breaks. All text stays Django-escaped, including usernames and message bodies.

`includes/message_form.html` takes a bound `form`, a named-route `action_url`,
and a `submit_label`. It supplies CSRF and delegates labels, help, error summaries,
and native controls to `includes/form_fields.html`. `ComposeMessageForm` keeps
the existing `user_id` and `body` field names; `ReplyForm` uses `body`. Recipients
exclude the current user. `?user_id=` preselects the recipient on GET; POST uses
the submitted recipient. Invalid submissions retain entered values and render
linked field errors. Textarea Enter inserts a newline; the submit button sends.
Forms and all messaging actions work without page JavaScript.

`includes/feedback.html` consumes Django `messages` once in the base template.
It maps severity to PF6 inline alerts, using `role="alert"` for errors/warnings
and `role="status"` for informational/success feedback. Form validation uses
the shared form error summary instead of enqueueing duplicate Django messages.
Thread GET marks only incoming unread messages read. The explicit CSRF-protected
mark-read POST redirects to the named `thread_detail` route. Thread GET/reply/read
remain participant-only; inbox remains scoped to the signed-in user's threads.

Messaging verification (November 8, 2026): nine isolated server cases in
`bookMng/test_messaging.py` cover empty/populated inbox, ordering, unread/read
timestamps, compose validation and preselection, retained input, escaped output,
send/reply, feedback consumption, participant authorization, and CSRF rejection.
Both opt-in Chrome cases additionally exercise inbox/compose/thread/reply/read,
textarea Enter, error focus, native controls, and long content at
360/768/1280px with JavaScript enabled and disabled. Full accessibility scanning,
200% zoom, and production static serving remain unverified.
