from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    class Role(models.TextChoices):
        EMPLOYEE = "employee", "Сотрудник"
        SPECIALIST = "specialist", "IT-специалист"

    role = models.CharField(
        "Роль", max_length=20, choices=Role.choices, default=Role.EMPLOYEE
    )
    phone = models.CharField("Телефон", max_length=20, blank=True)
    telegram_id = models.BigIntegerField(
        "Telegram ID", unique=True, null=True, blank=True
    )

    def __str__(self) -> str:
        return self.get_full_name() or self.username