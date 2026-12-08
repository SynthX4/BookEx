from django.urls import path
from . import views

urlpatterns = [
    path('', views.index, name='index'),
    path('postbook', views.postbook, name='postbook'),
    path('displaybooks', views.displaybooks, name='displaybooks'),
    path('book_detail/<int:book_id>', views.book_detail, name='book_detail'),
    path("books/<int:book_id>/comments/", views.comment_create, name="comment_create"),
    path("books/<int:book_id>/comments/<int:comment_id>/edit/", views.comment_edit, name="comment_edit"),
    path("books/<int:book_id>/comments/<int:comment_id>/delete/", views.comment_delete, name="comment_delete"),
    path('mybooks', views.mybooks, name='mybooks'),
    path('favorites/', views.favorites, name='favorites'),
    path('books/<int:book_id>/favorite/', views.set_favorite, name='set_favorite'),
    path('cart/', views.cart, name='cart'),
    path('cart/checkout/', views.cart_checkout, name='cart_checkout'),
    path('cart/<int:book_id>/add/', views.cart_add, name='cart_add'),
    path('cart/<int:book_id>/update/', views.cart_update, name='cart_update'),
    path('cart/<int:book_id>/remove/', views.cart_remove, name='cart_remove'),
    path('book_delete/<int:book_id>', views.book_delete, name='book_delete'),
    path("inbox/", views.inbox, name="inbox"),
    path("compose/", views.compose_message, name="compose_message"),
    path("thread/<int:thread_id>/", views.thread_detail, name="thread_detail"),
    path("thread/<int:thread_id>/mark-read/", views.mark_thread_read, name="mark_thread_read"),
    # NEW PAGES
    path("about/", views.about, name="about"),
    path("search/", views.search_books, name="search_books"),
]
