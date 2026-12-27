from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.http import FileResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from . import permissions, services
from accounts.models import User

from .forms import (
    AssignForm,
    AttachmentForm,
    CategoryForm,
    CommentForm,
    FilterForm,
    StatusForm,
    TicketForm,
)
from .models import Category, Ticket


def get_ticket(request, pk):
    """Чужая заявка выглядит как несуществующая (404)."""
    return get_object_or_404(permissions.visible_tickets(request.user), pk=pk)


def require(allowed):
    if not allowed:
        raise PermissionDenied


def show_errors(request, form):
    for errors in form.errors.values():
        for error in errors:
            messages.error(request, error)


@login_required
def home(request):
    return redirect("dashboard" if request.user.is_manager else "tickets:list")


@login_required
def dashboard(request):
    require(request.user.is_manager)
    tickets = permissions.visible_tickets(request.user)
    counts = tickets.aggregate(
        total=Count("pk"),
        **{value: Count("pk", filter=Q(status=value)) for value in Ticket.Status.values},
    )
    cards = [("Всего", counts["total"], "")]
    cards += [
        (label, counts[value], f"status={value}")
        for value, label in Ticket.Status.choices
    ]
    cards.append(("Просрочено", services.overdue(tickets).count(), "overdue=on"))
    workload = (
        User.objects.filter(role=User.Role.SPECIALIST, is_active=True)
        .annotate(
            open_count=Count(
                "assigned_tickets",
                filter=Q(assigned_tickets__status__in=services.ACTIVE),
            )
        )
        .order_by("-open_count", "username")
    )
    return render(
        request,
        "tickets/dashboard.html",
        {"cards": cards, "workload": workload, "latest": tickets[:8]},
    )


@login_required
def categories(request):
    require(request.user.is_manager)
    form = CategoryForm(request.POST or None)
    if form.is_valid():
        form.save()
        messages.success(request, "Категория добавлена.")
        return redirect("tickets:categories")
    return render(
        request,
        "tickets/categories.html",
        {"form": form, "categories": Category.objects.all()},
    )


@login_required
def ticket_list(request):
    tickets = permissions.visible_tickets(request.user)
    form = FilterForm(request.GET or None, user=request.user)
    if form.is_bound:
        form.is_valid()
        tickets = services.filter_tickets(tickets, form.cleaned_data)
    paginator = Paginator(tickets, 10)
    return render(
        request,
        "tickets/list.html",
        {
            "page": paginator.get_page(request.GET.get("page")),
            "filter_form": form,
            "can_create": permissions.can_create(request.user),
        },
    )


@login_required
def ticket_create(request):
    require(permissions.can_create(request.user))
    form = TicketForm(request.POST or None)
    if form.is_valid():
        form.instance.author = request.user
        ticket = form.save()
        messages.success(request, "Заявка создана.")
        return redirect("tickets:detail", pk=ticket.pk)
    return render(request, "tickets/form.html", {"form": form, "heading": "Новая заявка"})


@login_required
def ticket_edit(request, pk):
    ticket = get_ticket(request, pk)
    require(permissions.can_edit(request.user, ticket))
    form = TicketForm(request.POST or None, instance=ticket)
    if form.is_valid():
        form.save()
        messages.success(request, "Заявка обновлена.")
        return redirect("tickets:detail", pk=pk)
    return render(
        request, "tickets/form.html", {"form": form, "heading": f"Заявка #{pk}"}
    )


@login_required
def ticket_detail(request, pk):
    user = request.user
    ticket = get_ticket(request, pk)
    comments = ticket.comments.select_related("author")
    if not permissions.is_support(user):
        comments = comments.filter(is_internal=False)

    context = {
        "ticket": ticket,
        "comments": comments,
        "attachments": ticket.attachments.all(),
        "history": ticket.status_history.select_related("changed_by"),
        "can_edit": permissions.can_edit(user, ticket),
    }
    if permissions.can_change_status(user, ticket):
        context["status_form"] = StatusForm(user=user, ticket=ticket)
    if user.is_manager:
        context["assign_form"] = AssignForm(instance=ticket)
    if ticket.status != ticket.Status.CLOSED or user.is_manager:
        context["comment_form"] = CommentForm(
            allow_internal=permissions.is_support(user)
        )
    if permissions.can_attach(user, ticket):
        context["attachment_form"] = AttachmentForm()
    return render(request, "tickets/detail.html", context)


@login_required
@require_POST
def ticket_assign(request, pk):
    require(request.user.is_manager)
    ticket = get_ticket(request, pk)
    form = AssignForm(request.POST, instance=ticket)
    if form.is_valid():
        form.save()
        messages.success(request, "Исполнитель назначен.")
    else:
        show_errors(request, form)
    return redirect("tickets:detail", pk=pk)


@login_required
@require_POST
def ticket_status(request, pk):
    ticket = get_ticket(request, pk)
    require(permissions.can_change_status(request.user, ticket))
    form = StatusForm(request.POST, user=request.user, ticket=ticket)
    if form.is_valid():
        services.change_status(
            ticket,
            request.user,
            form.cleaned_data["status"],
            form.cleaned_data["comment"],
        )
        messages.success(request, "Статус изменён.")
    else:
        show_errors(request, form)
    return redirect("tickets:detail", pk=pk)


@login_required
@require_POST
def ticket_comment(request, pk):
    ticket = get_ticket(request, pk)
    form = CommentForm(
        request.POST, allow_internal=permissions.is_support(request.user)
    )
    if form.is_valid():
        services.add_comment(
            ticket,
            request.user,
            form.cleaned_data["body"],
            form.cleaned_data.get("is_internal", False),
        )
    else:
        show_errors(request, form)
    return redirect("tickets:detail", pk=pk)


@login_required
@require_POST
def ticket_attach(request, pk):
    ticket = get_ticket(request, pk)
    require(permissions.can_attach(request.user, ticket))
    form = AttachmentForm(request.POST, request.FILES)
    if form.is_valid():
        attachment = form.save(commit=False)
        attachment.ticket = ticket
        attachment.uploaded_by = request.user
        attachment.save()
        messages.success(request, "Файл загружен.")
    else:
        show_errors(request, form)
    return redirect("tickets:detail", pk=pk)


@login_required
def ticket_download(request, pk, file_pk):
    """Файлы отдаются только тем, кто видит заявку."""
    ticket = get_ticket(request, pk)
    attachment = get_object_or_404(ticket.attachments, pk=file_pk)
    return FileResponse(
        attachment.file.open("rb"),
        as_attachment=True,
        filename=attachment.original_name,
    )
