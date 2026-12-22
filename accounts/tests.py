from django.core.cache import cache
from django.test import TestCase
from django.urls import reverse
from .models import User

PW = "s3cure-Pass-phrase"


class AccountTests(TestCase):
    def setUp(self):
        cache.clear()

    def register(self, email="a@example.com"):
        return self.client.post(reverse("register"), {"email": email, "password1": PW, "password2": PW})

    def test_FR_ACC_01_email_registers_once(self):
        self.register()
        self.client.logout()
        self.register("A@Example.com")
        self.assertEqual(User.objects.count(), 1)

    def test_FR_ACC_02_login_and_logout(self):
        User.objects.create_user("a@example.com", PW)
        self.client.post(reverse("login"), {"username": "A@example.com", "password": PW})
        self.assertIn("_auth_user_id", self.client.session)
        self.client.post(reverse("logout"))
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_FR_ACC_03_username_unique_ignoring_case(self):
        User.objects.create_user("a@example.com", PW, username="Coder")
        self.register("b@example.com")
        response = self.client.post(reverse("username"), {"username": "coder"})
        self.assertContains(response, "taken")

    def test_FR_ACC_04_password_is_hashed(self):
        self.register()
        user = User.objects.get()
        self.assertNotEqual(user.password, PW)
        self.assertTrue(user.check_password(PW))

    def test_NFR_SEC_02_admin_needs_staff(self):
        self.register()
        self.assertEqual(self.client.get("/admin/").status_code, 302)

    def test_login_rate_limit(self):
        codes = [self.client.post(reverse("login"), {"username": "x@example.com", "password": "no"}).status_code for _ in range(11)]
        self.assertEqual(codes[-1], 429)
