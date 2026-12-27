from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    class Role(models.TextChoices):
        EMPLOYEE = "employee", "Сотрудник"
        SPECIALIST = "specialist", "IT-специалист"
        MANAGER = "manager", "Менеджер"
        ADMIN = "admin", "Администратор"

    role = models.CharField(
        "Роль", max_length=20, choices=Role.choices, default=Role.EMPLOYEE
    )
    phone = models.CharField("Телефон", max_length=20, blank=True)
    telegram_id = models.BigIntegerField(
        "Telegram ID", unique=True, null=True, blank=True
    )

    @property
    def is_employee(self) -> bool:
        return not self.is_manager and self.role == self.Role.EMPLOYEE

    @property
    def is_specialist(self) -> bool:
        return not self.is_manager and self.role == self.Role.SPECIALIST

    @property
    def is_manager(self) -> bool:
        """Менеджер, администратор или суперпользователь."""
        return self.is_superuser or self.role in (self.Role.MANAGER, self.Role.ADMIN)

    def __str__(self) -> str:
        return self.get_full_name() or self.username