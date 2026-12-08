from hashlib import sha256

from django.urls import reverse

from .models import CartItem, MainMenu


AVATAR_COLORS = ("blue", "green", "orange", "purple", "red", "teal", "yellow")


def account_avatar(request):
    if not request.user.is_authenticated:
        return {}
    # Pick a pseudorandom PatternFly color that stays stable for this account.
    seed = sha256(str(request.user.pk).encode()).digest()[0]
    return {"account_avatar_color": AVATAR_COLORS[seed % len(AVATAR_COLORS)]}


def cart_state(request):
    if not request.user.is_authenticated:
        return {}
    quantities = dict(
        CartItem.objects.filter(user=request.user).values_list("book_id", "quantity")
    )
    return {"cart_book_ids": quantities.keys(), "cart_item_count": sum(quantities.values())}


def navigation(request):
    """One menu for every application page, including built-in auth views."""
    items = [
        {"label": item.item, "url": item.get_absolute_url()}
        for item in MainMenu.objects.order_by("pk")
    ]
    if not items:
        items = [
            {"label": label, "url": reverse(route)}
            for label, route in (
                ("Home", "index"),
                ("Post Book", "postbook"),
                ("Display Books", "displaybooks"),
                ("Search", "search_books"),
                ("Compose Message", "compose_message"),
                ("Inbox", "inbox"),
            )
        ]
    home_url = reverse("index")
    about_url = reverse("about")
    # Use canonical Home and About Us entries and omit links rendered elsewhere in the shell.
    excluded_urls = {home_url, about_url, reverse("mybooks"), reverse("favorites"), reverse("cart")}
    items = [{"label": "Home", "url": home_url}] + [
        item for item in items if item["url"] not in excluded_urls
    ]
    items.append({"label": "About Us", "url": about_url})
    route = request.resolver_match.url_name if request.resolver_match else None
    for item in items:
        item["current"] = "page" if item["url"] == request.path else ""
        # A conversation belongs to Inbox, but Inbox isn't the current page.
        if route in ("thread_detail", "mark_thread_read") and item["url"] == reverse("inbox"):
            item["current"] = "true"
    return {"navigation_items": items}
