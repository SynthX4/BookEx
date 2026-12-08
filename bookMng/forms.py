#from conda.notices import fetch
from django import forms
from django.forms import ModelForm
from .models import MAX_CART_QUANTITY, Book, Comment, Rating
from django.contrib.auth import get_user_model

class BookForm(ModelForm):
    class Meta:
        model = Book
        fields = ['name', 'web', 'price', 'picture']


class CartQuantityForm(forms.Form):
    quantity = forms.IntegerField(min_value=1, max_value=MAX_CART_QUANTITY)


class RatingForm(ModelForm):
    class Meta:
        model = Rating
        fields = ["score"]
        labels = {"score": "Your rating"}
        help_texts = {"score": "Choose a rating from 1 to 5 stars."}


class CommentForm(ModelForm):
    class Meta:
        model = Comment
        fields = ["body"]
        labels = {"body": "Comment"}
        widgets = {"body": forms.Textarea(attrs={"rows": 4})}
        help_texts = {"body": "Maximum 2,000 characters."}
        error_messages = {"body": {"required": "Enter a comment."}}


class ReplyForm(forms.Form):
    body = forms.CharField(
        label="Message", widget=forms.Textarea(attrs={"rows": 6}),
        error_messages={"required": "Message body cannot be empty."},
    )


class ComposeMessageForm(ReplyForm):
    user_id = forms.ModelChoiceField(
        label="Recipient", queryset=get_user_model().objects.none(),
        empty_label="Select a user",
        error_messages={
            "required": "Please choose a recipient.",
            "invalid_choice": "Please choose an available recipient other than yourself.",
        },
    )
    field_order = ["user_id", "body"]

    def __init__(self, *args, user, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["user_id"].queryset = (
            get_user_model().objects.exclude(pk=user.pk).order_by("username")
        )
