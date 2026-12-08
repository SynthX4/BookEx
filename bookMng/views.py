from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.views import redirect_to_login
from django.db import IntegrityError
from django.db.models import Avg, BooleanField, Count, Exists, OuterRef, Q, Value
from django.http import HttpResponseRedirect
from django.urls import reverse, reverse_lazy
from django.views.generic.edit import CreateView

from .models import MainMenu, Book
from .forms import BookForm, CartQuantityForm, CommentForm, ComposeMessageForm, RatingForm, ReplyForm

from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.templatetags.static import static
from django.http import Http404, HttpRequest, HttpResponse, HttpResponseBadRequest
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_GET, require_http_methods, require_POST

from .cart import get_cart_summary
from .models import CartItem, Comment, Favorite, MessageThread, PrivateMessage, Rating

# Create your views here.
def index(request):
    return render(
        request,
      'bookMng/index.html',
      {
        'item_list': MainMenu.objects.all()
      }
    )

def about(request):
    return render(
        request,
        'bookMng/about.html',
        {
            'item_list': MainMenu.objects.all()
        }
    )

def _book_cover_url(book):
    if not book.picture:
        return ''
    # Legacy uploads live in static; other storage backends own their URLs.
    if book.picture.name.startswith('bookEx/static/'):
        return static(book.picture.name.removeprefix('bookEx/static/'))
    return book.picture.url


def _with_favorite_state(books, user):
    """Annotate the current user's state without a query for each book."""
    state = (
        Exists(Favorite.objects.filter(user=user, book_id=OuterRef('pk')))
        if user.is_authenticated else Value(False, output_field=BooleanField())
    )
    return books.annotate(is_favorited=state)


@login_required
@require_GET
def favorites(request):
    books = _with_favorite_state(
        Book.objects.filter(favorites__user=request.user).select_related('username').order_by('name', 'pk'),
        request.user,
    )
    for book in books:
        book.cover_url = _book_cover_url(book)
    return render(request, 'bookMng/favorites.html', {'books': books})


@login_required
@require_POST
def set_favorite(request, book_id):
    book = get_object_or_404(Book, pk=book_id)
    action = request.POST.get('action')
    if action == 'add':
        Favorite.objects.get_or_create(user=request.user, book=book)
    elif action == 'remove':
        Favorite.objects.filter(user=request.user, book=book).delete()
    else:
        return HttpResponseBadRequest('Choose add or remove.')

    destination = request.POST.get('next', '')
    if not url_has_allowed_host_and_scheme(
        destination, allowed_hosts={request.get_host()}, require_https=request.is_secure(),
    ):
        destination = reverse_lazy('favorites')
    return redirect(destination)


@login_required
@require_GET
def cart(request):
    return _render_cart(request)


def _render_cart(request, invalid_book_id=None):
    summary = get_cart_summary(request.user)
    rows = [
        (
            item,
            CartQuantityForm(
                request.POST if item.book_id == invalid_book_id else None,
                auto_id=f"cart_{item.book_id}_%s",
                initial={"quantity": item.quantity},
            ),
        )
        for item in summary.items
    ]
    return render(
        request,
        "bookMng/cart.html",
        {"cart": summary, "rows": rows},
        status=400 if invalid_book_id is not None else 200,
    )


@login_required
@require_GET
def cart_checkout(request):
    return render(request, "bookMng/cart_checkout.html", {"cart": get_cart_summary(request.user)})


@require_POST
def cart_add(request, book_id):
    if not request.user.is_authenticated:
        return redirect_to_login(reverse("book_detail", args=[book_id]))

    book = Book.objects.filter(pk=book_id).first()
    if book is None:
        messages.warning(request, "This listing is no longer available.")
        return redirect("cart")
    if book.username_id == request.user.pk:
        messages.warning(request, "You cannot add your own listing to your cart.")
        return redirect("book_detail", book_id=book_id)

    try:
        _, created = CartItem.objects.get_or_create(user=request.user, book=book)
    except IntegrityError:
        # The listing may have been deleted since the availability check.
        if Book.objects.filter(pk=book_id).exists():
            raise
        messages.warning(request, "This listing is no longer available.")
    else:
        if created:
            messages.success(request, "Book added to your cart.")
        else:
            messages.info(request, "This book is already in your cart.")
    return redirect("cart")


@require_POST
def cart_update(request, book_id):
    if not request.user.is_authenticated:
        return redirect_to_login(reverse("cart"))

    items = CartItem.objects.filter(user=request.user, book_id=book_id)
    form = CartQuantityForm(request.POST)
    if form.is_valid():
        if items.update(quantity=form.cleaned_data["quantity"]):
            messages.success(request, "Cart quantity updated.")
        else:
            messages.warning(request, "This listing is no longer in your cart.")
        return redirect("cart")
    if items.exists():
        return _render_cart(request, invalid_book_id=book_id)
    messages.warning(request, "This listing is no longer in your cart.")
    return redirect("cart")


@require_POST
def cart_remove(request, book_id):
    if not request.user.is_authenticated:
        return redirect_to_login(reverse("cart"))

    deleted, _ = CartItem.objects.filter(user=request.user, book_id=book_id).delete()
    if deleted:
        messages.success(request, "Book removed from your cart.")
    return redirect("cart")


def search_books(request):
    query = request.GET.get('q', '').strip()
    sort_options = {
        'newest': ('-publishdate', '-pk'),
        'price_asc': ('price', 'pk'),
        'price_desc': ('-price', 'pk'),
        'title': ('name', 'pk'),
    }
    sort = request.GET.get('sort', 'newest')
    if sort not in sort_options:
        sort = 'newest'

    books = Book.objects.none()

    if query:
        books = Book.objects.select_related('username').filter(
            Q(name__icontains=query) |
            Q(username__username__icontains=query)
        ).order_by(*sort_options[sort])

    page = Paginator(_with_favorite_state(books, request.user), 12).get_page(request.GET.get('page'))
    for book in page.object_list:
        book.cover_url = _book_cover_url(book)

    return render(
        request,
        'bookMng/search.html',
        {
            'item_list': MainMenu.objects.all(),
            'books': page.object_list,
            'page_obj': page,
            'query': query,
            'sort': sort,
        }
    )

@login_required(login_url=reverse_lazy('login'))
def postbook(request):
    submitted = False
    if request.method == 'POST':
        form = BookForm(request.POST, request.FILES)
        if form.is_valid():
            #form.save()
            book = form.save(commit=False)
            try:
                book.username = request.user
            except Exception:
                pass
            book.save()

            return HttpResponseRedirect('/postbook?submitted=True')
    else:
        form = BookForm()
        if 'submitted' in request.GET:
            submitted = True

    return render(request,
                  'bookMng/postbook.html',
                  {
                      'form': form,
                      'item_list': MainMenu.objects.all(),
                      'submitted': submitted
                  })

@login_required(login_url=reverse_lazy('login'))
def displaybooks(request):
    books = _with_favorite_state(Book.objects.select_related('username'), request.user)
    return render(request,
        'bookMng/displaybooks.html',
        {
        'item_list': MainMenu.objects.all(),
        'books': books
    })

def _book_rating_form(book, user, data=None):
    user_rating = None
    if user.is_authenticated:
        user_rating = Rating.objects.filter(book=book, user=user).first()
    return RatingForm(data, instance=user_rating)


@require_http_methods(["GET", "HEAD", "POST"])
def book_detail(request, book_id):
    book = get_object_or_404(_with_favorite_state(Book.objects.all(), request.user), id=book_id)
    rating_form = _book_rating_form(
        book, request.user, request.POST if request.method == "POST" else None
    )
    if request.method == "POST":
        if not request.user.is_authenticated:
            return redirect_to_login(request.get_full_path())
        if rating_form.is_valid():
            rating = rating_form.save(commit=False)
            rating.book = book
            rating.user = request.user
            rating.save()
            messages.success(request, "Your rating has been saved.")
            return HttpResponseRedirect(reverse("book_detail", args=[book.pk]))

    return _render_book_detail(request, book, rating_form)


def _render_book_detail(request, book, rating_form, comment_form=None):
    book.cover_url = _book_cover_url(book)
    ratings = book.ratings.select_related("user").all()
    rating_summary = ratings.aggregate(average=Avg("score"), count=Count("pk"))

    return render(request,'bookMng/book_detail.html', {
        'item_list': MainMenu.objects.all(),
        'book': book,
        'rating_form': rating_form,
        'user_rating': rating_form.instance if rating_form.instance.pk else None,
        'ratings': ratings,
        'average_rating': rating_summary["average"],
        'rating_count': rating_summary["count"],
        'comments': book.comments.select_related("author"),
        'comment_form': comment_form if comment_form is not None else CommentForm(),
    })


@require_POST
def comment_create(request, book_id):
    detail_url = reverse("book_detail", args=[book_id], fragment="comments")
    if not request.user.is_authenticated:
        return redirect_to_login(detail_url)

    book = get_object_or_404(_with_favorite_state(Book.objects.all(), request.user), pk=book_id)
    form = CommentForm(request.POST)
    if form.is_valid():
        comment = form.save(commit=False)
        comment.book = book
        comment.author = request.user
        comment.save()
        messages.success(request, "Your comment has been posted.")
        return redirect(detail_url)

    return _render_book_detail(request, book, _book_rating_form(book, request.user), form)


@login_required
@require_http_methods(["GET", "HEAD", "POST"])
def comment_edit(request, book_id, comment_id):
    owned_comments = Comment.objects.filter(book_id=book_id, author=request.user)
    comment = get_object_or_404(owned_comments.select_related("book"), pk=comment_id)
    form = CommentForm(
        request.POST if request.method == "POST" else None,
        instance=comment,
    )
    if request.method == "POST" and form.is_valid():
        updated = owned_comments.filter(pk=comment.pk).update(
            body=form.cleaned_data["body"], updated_at=timezone.now()
        )
        if not updated:
            raise Http404("Comment not found.")
        messages.success(request, "Your comment has been updated.")
        return redirect(reverse("book_detail", args=[book_id], fragment="comments"))

    return render(request, "bookMng/comment_edit.html", {"comment": comment, "form": form})


@require_POST
def comment_delete(request, book_id, comment_id):
    detail_url = reverse("book_detail", args=[book_id], fragment="comments")
    if not request.user.is_authenticated:
        return redirect_to_login(detail_url)

    comment = get_object_or_404(Comment, pk=comment_id, book_id=book_id, author=request.user)
    comment.delete()
    messages.success(request, "Your comment has been deleted.")
    return redirect(detail_url)


@login_required
def mybooks(request):
    books = _with_favorite_state(Book.objects.filter(username=request.user), request.user)

    return render(request,'bookMng/mybooks.html', {
        'item_list': MainMenu.objects.all(),
        'books': books
    })


def book_delete(request, book_id):
    book = Book.objects.get(id=book_id)
    book.delete()

    return render(request,'bookMng/book_delete.html', {
        'item_list': MainMenu.objects.all(),
    })


class Register(CreateView):
    template_name = 'registration/register.html'
    form_class = UserCreationForm
    success_url = reverse_lazy('register-success')

    def form_valid(self, form):
        form.save()
        return HttpResponseRedirect(self.success_url)


User = get_user_model()


@login_required
@require_GET
def inbox(request: HttpRequest) -> HttpResponse:
    threads = (
        MessageThread.objects
        .filter(Q(user1=request.user) | Q(user2=request.user))
        .prefetch_related("messages", "user1", "user2")
        .order_by("-updated_at")
    )

    thread_data = []
    for thread in threads:
        other_user = thread.other_user(request.user)
        latest_message = thread.latest_message()
        unread_count = thread.unread_count_for(request.user)
        thread_data.append(
            {
                "thread": thread,
                "other_user": other_user,
                "latest_message": latest_message,
                "unread_count": unread_count,
            }
        )

    context = {
        "thread_data": thread_data,
        'item_list': MainMenu.objects.all(),
    }
    return render(request, "bookMng/inbox.html", context)

@login_required
@require_http_methods(["GET", "POST"])
def thread_detail(request: HttpRequest, thread_id: int) -> HttpResponse:
    thread = get_object_or_404(
        MessageThread.objects.select_related("user1", "user2"),
        pk=thread_id,
    )

    if not thread.has_participant(request.user):
        raise Http404("Message thread not found.")

    form = ReplyForm(request.POST if request.method == "POST" else None)
    form.fields["body"].label = "Reply"
    if request.method == "POST" and form.is_valid():
        PrivateMessage.objects.create(
            thread=thread, sender=request.user,
            recipient=thread.other_user(request.user), body=form.cleaned_data["body"],
        )
        thread.save(update_fields=["updated_at"])
        messages.success(request, "Message sent.")
        return redirect("thread_detail", thread_id=thread.id)

    thread_messages = thread.messages.select_related("sender", "recipient").all()

    unread_messages = thread_messages.filter(recipient=request.user, is_read=False)
    if request.method == "GET":
        for msg in unread_messages:
            msg.mark_as_read()

    context = {
        "thread": thread,
        "other_user": thread.other_user(request.user),
        "thread_messages": thread_messages,
        "form": form,
        'item_list': MainMenu.objects.all(),
    }
    return render(request, "bookMng/thread.html", context)

@login_required
@require_http_methods(["GET", "POST"])
def compose_message(request: HttpRequest) -> HttpResponse:
    initial = {}
    if request.method == "GET" and request.GET.get("user_id"):
        try:
            selected_id = int(request.GET["user_id"])
        except ValueError:
            raise Http404("Recipient not found.")
        selected_user = get_object_or_404(User, pk=selected_id)
        if selected_user == request.user:
            messages.error(request, "You cannot send a message to yourself.")
            return redirect("inbox")
        initial["user_id"] = selected_user

    form = ComposeMessageForm(
        request.POST if request.method == "POST" else None,
        user=request.user, initial=initial,
    )
    if request.method == "POST" and form.is_valid():
        recipient = form.cleaned_data["user_id"]
        thread = MessageThread.get_or_create_thread(request.user, recipient)
        PrivateMessage.objects.create(
            thread=thread, sender=request.user, recipient=recipient,
            body=form.cleaned_data["body"],
        )
        thread.save(update_fields=["updated_at"])
        messages.success(request, f"Message sent to {recipient.username}.")
        return redirect("thread_detail", thread_id=thread.id)

    return render(request, "bookMng/compose.html", {
        "form": form, "item_list": MainMenu.objects.all(),
    })


@login_required
@require_POST
def mark_thread_read(request: HttpRequest, thread_id: int) -> HttpResponse:
    thread = get_object_or_404(MessageThread, pk=thread_id)

    if not thread.has_participant(request.user):
        raise Http404("Message thread not found.")

    unread_messages = thread.messages.filter(recipient=request.user, is_read=False)
    for msg in unread_messages:
        msg.mark_as_read()

    messages.success(request, "Thread marked as read.")
    return redirect("thread_detail", thread_id=thread.id)
