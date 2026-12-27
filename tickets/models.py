from pathlib import Path

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import FileExtensionValidator
from django.db import models
from django.utils import timezone

ALLOWED_EXTENSIONS = ["pdf", "doc", "docx", "xls", "xlsx", "txt", "png", "jpg", "jpeg"]
MAX_FILE_SIZE = 10 * 1024 * 1024


def validate_file_size(file):
    if file.size > MAX_FILE_SIZE:
        raise ValidationError("Размер файла не должен превышать 10 МБ.")


class Category(models.Model):
    name = models.CharField("Название", max_length=100, unique=True)
    description = models.TextField("Описание", blank=True)
    is_active = models.BooleanField("Активна", default=True)

    class Meta:
        verbose_name = "Категория"
        verbose_name_plural = "Категории"
        ordering = ["name"]

    def __str__(self) -> str:
        return self.name


class Ticket(models.Model):
    class Status(models.TextChoices):
        NEW = "new", "Новая"
        IN_PROGRESS = "in_progress", "В работе"
        RESOLVED = "resolved", "Решена"
        CLOSED = "closed", "Закрыта"

    class Priority(models.IntegerChoices):
        LOW = 1, "Низкий"
        MEDIUM = 2, "Средний"
        HIGH = 3, "Высокий"

    title = models.CharField("Тема", max_length=150)
    description = models.TextField("Описание")
    status = models.CharField(
        "Статус", max_length=20, choices=Status.choices, default=Status.NEW
    )
    priority = models.PositiveSmallIntegerField(
        "Приоритет", choices=Priority.choices, default=Priority.MEDIUM
    )
    category = models.ForeignKey(
        Category,
        verbose_name="Категория",
        on_delete=models.PROTECT,
        related_name="tickets",
        null=True,
        blank=True,
    )
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name="Автор",
        on_delete=models.PROTECT,
        related_name="created_tickets",
    )
    assignee = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name="Исполнитель",
        on_delete=models.SET_NULL,
        related_name="assigned_tickets",
        null=True,
        blank=True,
        limit_choices_to={"role": "specialist"},
    )
    due_date = models.DateField("Срок", null=True, blank=True)
    created_at = models.DateTimeField("Создана", auto_now_add=True)
    updated_at = models.DateTimeField("Обновлена", auto_now=True)
    resolved_at = models.DateTimeField(
        "Решена в", null=True, blank=True, editable=False
    )
    closed_at = models.DateTimeField("Закрыта в", null=True, blank=True, editable=False)

    class Meta:
        verbose_name = "Заявка"
        verbose_name_plural = "Заявки"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["status"]),
            models.Index(fields=["priority"]),
            models.Index(fields=["created_at"]),
        ]

    def __str__(self) -> str:
        return f"#{self.pk} {self.title}"

    @property
    def is_overdue(self) -> bool:
        if not self.due_date or self.status in (self.Status.RESOLVED, self.Status.CLOSED):
            return False
        return self.due_date < timezone.localdate()

    def clean(self):
        super().clean()
        if self.assignee_id and self.assignee.role != "specialist":
            raise ValidationError({"assignee": "Исполнитель должен быть IT-специалистом."})

    def save(self, *args, **kwargs):
        now = timezone.now()
        done = (self.Status.RESOLVED, self.Status.CLOSED)
        self.resolved_at = (self.resolved_at or now) if self.status in done else None
        closed = self.status == self.Status.CLOSED
        self.closed_at = (self.closed_at or now) if closed else None

        update_fields = kwargs.get("update_fields")
        if update_fields is not None:
            kwargs["update_fields"] = {
                *update_fields, "resolved_at", "closed_at", "updated_at"
            }
        super().save(*args, **kwargs)


class TicketComment(models.Model):
    ticket = models.ForeignKey(Ticket, on_delete=models.CASCADE, related_name="comments")
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    body = models.TextField("Комментарий")
    is_internal = models.BooleanField("Внутренний", default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Комментарий"
        verbose_name_plural = "Комментарии"
        ordering = ["created_at"]

    def __str__(self) -> str:
        return f"Комментарий к заявке #{self.ticket_id}"


class TicketAttachment(models.Model):
    ticket = models.ForeignKey(
        Ticket, on_delete=models.CASCADE, related_name="attachments"
    )
    uploaded_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    file = models.FileField(
        "Файл",
        upload_to="attachments/%Y/%m/",
        validators=[FileExtensionValidator(ALLOWED_EXTENSIONS), validate_file_size],
    )
    original_name = models.CharField(max_length=255, editable=False)
    uploaded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Вложение"
        verbose_name_plural = "Вложения"

    def __str__(self) -> str:
        return self.original_name

    def save(self, *args, **kwargs):
        if not self.original_name:
            self.original_name = Path(self.file.name).name[:255]
        super().save(*args, **kwargs)


class TicketStatusHistory(models.Model):
    ticket = models.ForeignKey(
        Ticket, on_delete=models.CASCADE, related_name="status_history"
    )
    changed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    from_status = models.CharField("Было", max_length=20, choices=Ticket.Status.choices)
    to_status = models.CharField("Стало", max_length=20, choices=Ticket.Status.choices)
    comment = models.CharField("Комментарий", max_length=255, blank=True)
    changed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Изменение статуса"
        verbose_name_plural = "История статусов"
        ordering = ["-changed_at"]

    def __str__(self) -> str:
        return f"#{self.ticket_id}: {self.from_status} → {self.to_status}"
