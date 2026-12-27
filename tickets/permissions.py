from .models import Ticket


def visible_tickets(user):
    """Заявки, которые пользователь имеет право видеть."""
    tickets = Ticket.objects.select_related("author", "assignee", "category")
    if user.is_manager:
        return tickets
    if user.is_specialist:
        return tickets.filter(assignee=user)
    return tickets.filter(author=user)


def can_create(user) -> bool:
    return user.is_manager or user.is_employee


def can_edit(user, ticket) -> bool:
    if user.is_manager:
        return True
    return user.is_employee and ticket.author_id == user.id


def can_change_status(user, ticket) -> bool:
    return user.is_manager or ticket.assignee_id == user.id


def can_attach(user, ticket) -> bool:
    return user.is_manager or ticket.status != Ticket.Status.CLOSED


def is_support(user) -> bool:
    """Видит внутренние комментарии."""
    return user.is_manager or user.is_specialist
