from django import forms

from accounts.models import User

from .models import Category, Ticket, TicketAttachment, TicketComment
from .services import ACTIVE, FINISHED


class TicketForm(forms.ModelForm):
    class Meta:
        model = Ticket
        fields = ("title", "description", "category", "priority")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["category"].queryset = Category.objects.filter(is_active=True)


class AssignForm(forms.ModelForm):
    class Meta:
        model = Ticket
        fields = ("assignee", "due_date")
        widgets = {"due_date": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d")}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["assignee"].queryset = User.objects.filter(
            role=User.Role.SPECIALIST, is_active=True
        )


class StatusForm(forms.Form):
    status = forms.ChoiceField(label="Новый статус")
    comment = forms.CharField(label="Комментарий", max_length=255, required=False)

    def __init__(self, *args, user, ticket, **kwargs):
        super().__init__(*args, **kwargs)
        locked = ticket.status in FINISHED and not user.is_manager
        self.fields["status"].choices = [
            (value, label)
            for value, label in Ticket.Status.choices
            if value != ticket.status and not (locked and value in ACTIVE)
        ]


class CommentForm(forms.ModelForm):
    class Meta:
        model = TicketComment
        fields = ("body", "is_internal")
        widgets = {"body": forms.Textarea(attrs={"rows": 3})}

    def __init__(self, *args, allow_internal, **kwargs):
        super().__init__(*args, **kwargs)
        if not allow_internal:
            del self.fields["is_internal"]


class AttachmentForm(forms.ModelForm):
    class Meta:
        model = TicketAttachment
        fields = ("file",)
