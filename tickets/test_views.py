from django.test import TestCase
from django.urls import reverse

from accounts.models import User

from .models import Ticket


class AccessTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user("owner")
        self.other = User.objects.create_user("other")
        self.spec = User.objects.create_user("spec", role=User.Role.SPECIALIST)
        self.manager = User.objects.create_user("boss", role=User.Role.MANAGER)
        self.ticket = Ticket.objects.create(
            title="Принтер", description="Не печатает", author=self.owner
        )

    def url(self, name):
        return reverse(f"tickets:{name}", args=[self.ticket.pk])

    def open_as(self, user, name="detail"):
        self.client.force_login(user)
        return self.client.get(self.url(name)).status_code

    def test_anonymous_is_redirected_to_login(self):
        response = self.client.get(self.url("detail"))
        self.assertIn(reverse("accounts:login"), response.url)

    def test_visibility_by_role(self):
        self.assertEqual(self.open_as(self.owner), 200)
        self.assertEqual(self.open_as(self.manager), 200)
        self.assertEqual(self.open_as(self.other), 404)
        self.assertEqual(self.open_as(self.spec), 404)
        self.ticket.assignee = self.spec
        self.ticket.save()
        self.assertEqual(self.open_as(self.spec), 200)
        self.assertEqual(self.open_as(self.spec, "edit"), 403)

    def test_employee_cannot_change_status_or_assignee(self):
        self.client.force_login(self.owner)
        response = self.client.post(self.url("status"), {"status": "closed"})
        self.assertEqual(response.status_code, 403)
        response = self.client.post(self.url("assign"), {"assignee": self.spec.pk})
        self.assertEqual(response.status_code, 403)

    def test_manager_assigns_and_specialist_resolves(self):
        self.client.force_login(self.manager)
        self.client.post(self.url("assign"), {"assignee": self.spec.pk})
        self.client.force_login(self.spec)
        self.client.post(self.url("status"), {"status": "resolved"})
        self.ticket.refresh_from_db()
        self.assertEqual(self.ticket.status, Ticket.Status.RESOLVED)

    def test_create_sets_author(self):
        self.client.force_login(self.other)
        self.client.post(
            reverse("tickets:create"),
            {"title": "Wi-Fi", "description": "Нет сети", "priority": 2},
        )
        self.assertEqual(Ticket.objects.get(title="Wi-Fi").author, self.other)

    def test_registration_logs_in(self):
        response = self.client.post(
            reverse("accounts:register"),
            {"username": "new", "password1": "Str0ng-pass-123", "password2": "Str0ng-pass-123"},
        )
        self.assertRedirects(response, "/", fetch_redirect_response=False)
        self.assertIn("_auth_user_id", self.client.session)
