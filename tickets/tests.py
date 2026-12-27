from django.core.exceptions import PermissionDenied, ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.urls import reverse

from accounts.models import User

from .models import Ticket, TicketAttachment
from .services import add_comment, change_status


class TicketRulesTests(TestCase):
    def setUp(self):
        self.employee = User.objects.create_user("emp")
        self.specialist = User.objects.create_user("spec", role=User.Role.SPECIALIST)
        self.ticket = Ticket.objects.create(
            title="Интернет", description="Не работает", author=self.employee
        )

    def test_status_change_writes_history_and_dates(self):
        change_status(self.ticket, self.specialist, Ticket.Status.CLOSED)
        self.ticket.refresh_from_db()
        self.assertIsNotNone(self.ticket.resolved_at)
        self.assertIsNotNone(self.ticket.closed_at)
        self.assertEqual(self.ticket.status_history.count(), 1)

    def test_only_manager_can_reopen(self):
        change_status(self.ticket, self.specialist, Ticket.Status.RESOLVED)
        with self.assertRaises(PermissionDenied):
            change_status(self.ticket, self.specialist, Ticket.Status.NEW)

    def test_employee_cannot_comment_closed_ticket(self):
        change_status(self.ticket, self.specialist, Ticket.Status.CLOSED)
        with self.assertRaises(PermissionDenied):
            add_comment(self.ticket, self.employee, "Ещё вопрос")

    def test_assignee_must_be_specialist(self):
        self.ticket.assignee = self.employee
        with self.assertRaises(ValidationError):
            self.ticket.full_clean()

    def test_attachment_rejects_exe(self):
        attachment = TicketAttachment(
            ticket=self.ticket,
            uploaded_by=self.employee,
            file=SimpleUploadedFile("virus.exe", b"x"),
        )
        with self.assertRaises(ValidationError):
            attachment.full_clean()

    def test_admin_status_change_writes_history(self):
        boss = User.objects.create_superuser("boss", password="x")
        self.client.force_login(boss)
        data = {
            "title": "Интернет", "description": "Не работает", "status": "resolved",
            "priority": "2", "author": self.employee.pk,
        }
        for prefix in ("comments", "attachments", "status_history"):
            data[f"{prefix}-TOTAL_FORMS"] = 0
            data[f"{prefix}-INITIAL_FORMS"] = 0
        url = reverse("admin:tickets_ticket_change", args=[self.ticket.pk])
        self.assertEqual(self.client.post(url, data).status_code, 302)
        self.assertEqual(self.ticket.status_history.count(), 1)
