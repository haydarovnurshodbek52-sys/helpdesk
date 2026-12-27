from django.test import TestCase
from django.urls import reverse

from accounts.models import User

from .models import Ticket


class DashboardAndFilterTests(TestCase):
    def setUp(self):
        self.manager = User.objects.create_user("boss", role=User.Role.MANAGER)
        self.employee = User.objects.create_user("emp")
        for number in range(12):
            Ticket.objects.create(
                title=f"Заявка {number}", description="-", author=self.employee
            )
        Ticket.objects.create(
            title="Printer", description="-", author=self.manager, status="closed"
        )

    def test_dashboard_is_for_managers_only(self):
        self.client.force_login(self.employee)
        self.assertEqual(self.client.get(reverse("dashboard")).status_code, 403)
        self.client.force_login(self.manager)
        self.assertEqual(self.client.get(reverse("dashboard")).status_code, 200)

    def test_home_depends_on_role(self):
        self.client.force_login(self.manager)
        self.assertRedirects(self.client.get("/"), reverse("dashboard"))
        self.client.force_login(self.employee)
        self.assertRedirects(self.client.get("/"), reverse("tickets:list"))

    def test_filters_and_pagination(self):
        self.client.force_login(self.manager)
        url = reverse("tickets:list")
        self.assertEqual(len(self.client.get(url).context["page"]), 10)
        self.assertEqual(len(self.client.get(url, {"page": 2}).context["page"]), 3)
        found = self.client.get(url, {"q": "print", "status": "closed"})
        self.assertEqual(len(found.context["page"]), 1)

    def test_search_never_shows_foreign_tickets(self):
        self.client.force_login(self.employee)
        response = self.client.get(reverse("tickets:list"), {"q": "Printer"})
        self.assertEqual(len(response.context["page"]), 0)

    def test_manager_creates_category(self):
        self.client.force_login(self.manager)
        self.client.post(reverse("tickets:categories"), {"name": "Сеть", "is_active": "on"})
        self.assertContains(self.client.get(reverse("tickets:categories")), "Сеть")
