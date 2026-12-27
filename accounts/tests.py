from django.test import TestCase

from .forms import RegistrationForm
from .models import User


class UserRoleTests(TestCase):
    def test_default_role_is_employee(self):
        user = User.objects.create_user("ali", password="Str0ng-pass-123")
        self.assertTrue(user.is_employee)
        self.assertFalse(user.is_manager)

    def test_superuser_is_manager(self):
        user = User.objects.create_superuser("boss", password="Str0ng-pass-123")
        self.assertTrue(user.is_manager)
        self.assertFalse(user.is_employee)

    def test_registration_cannot_choose_role(self):
        form = RegistrationForm(
            data={
                "username": "vali",
                "password1": "Str0ng-pass-123",
                "password2": "Str0ng-pass-123",
                "role": User.Role.ADMIN,
            }
        )
        self.assertTrue(form.is_valid(), form.errors)
        self.assertEqual(form.save().role, User.Role.EMPLOYEE)