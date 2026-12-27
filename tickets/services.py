from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.db.models import Q
from django.utils import timezone

from .models import Ticket, TicketComment, TicketStatusHistory

FINISHED = (Ticket.Status.RESOLVED, Ticket.Status.CLOSED)
ACTIVE = (Ticket.Status.NEW, Ticket.Status.IN_PROGRESS)


@transaction.atomic
def change_status(ticket, user, new_status, comment=""):
    """Единственное место смены статуса: сохраняет заявку и пишет историю."""
    if new_status not in Ticket.Status.values:
        raise ValidationError("Неизвестный статус.")

    old_status = ticket.status
    if old_status == new_status:
        return ticket

    if old_status in FINISHED and new_status in ACTIVE and not user.is_manager:
        raise PermissionDenied("Открыть заявку заново может только менеджер.")

    ticket.status = new_status
    ticket.save(update_fields=["status"])
    TicketStatusHistory.objects.create(
        ticket=ticket,
        changed_by=user,
        from_status=old_status,
        to_status=new_status,
        comment=comment,
    )
    return ticket


def add_comment(ticket, user, body, is_internal=False):
    if ticket.status == Ticket.Status.CLOSED and not user.is_manager:
        raise PermissionDenied("Заявка закрыта, комментировать нельзя.")

    comment = TicketComment(
        ticket=ticket, author=user, body=body, is_internal=is_internal
    )
    comment.full_clean()
    comment.save()
    return comment


def overdue(tickets):
    return tickets.filter(status__in=ACTIVE, due_date__lt=timezone.localdate())


def filter_tickets(tickets, data):
    """Применяет проверенные значения FilterForm."""
    if query := data.get("q"):
        tickets = tickets.filter(
            Q(title__icontains=query) | Q(description__icontains=query)
        )
    for field in ("status", "priority", "category", "assignee", "author"):
        if value := data.get(field):
            tickets = tickets.filter(**{field: value})
    if data.get("overdue"):
        tickets = overdue(tickets)
    return tickets
