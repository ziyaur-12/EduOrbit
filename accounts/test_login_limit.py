from datetime import timedelta

from django.contrib.auth.models import User
from django.core import mail
from django.test import Client, TestCase, override_settings
from django.utils import timezone

from .models import LoginLimit


@override_settings(PASSWORD_HASHERS=['django.contrib.auth.hashers.MD5PasswordHasher'])
class LoginLimitTests(TestCase):
    url = '/accounts/login/'

    def setUp(self):
        self.owner = User.objects.create_superuser('owner', 'owner@example.org', 'valid-pass')
        User.objects.create_user('reader', password='valid-pass')

    def attempt(self, username='owner', password='incorrect'):
        return Client().post(self.url, {'username': username, 'password': password})

    def block(self, username):
        for _ in range(4):
            self.assertEqual(self.attempt(username).status_code, 200)
        response = self.attempt(username)
        self.assertContains(response, 'Too many sign-in attempts', status_code=429)
        self.assertTrue(0 < int(response['Retry-After']) <= 900)

    def test_shared_lock_and_expiry(self):
        self.block('owner')
        expiry = LoginLimit.objects.get().expires
        self.assertEqual(self.attempt(' owner ', 'valid-pass').status_code, 429)
        self.assertEqual(LoginLimit.objects.get().expires, expiry)
        self.assertFalse(mail.outbox)
        self.assertEqual(self.attempt('reader', 'valid-pass').url, '/dashboard/')
        LoginLimit.objects.update(expires=timezone.now() - timedelta(seconds=1))
        self.assertEqual(self.attempt('owner', 'valid-pass').url, '/accounts/login/code/')
        self.assertEqual(len(mail.outbox), 1)

    def test_success_and_unknown(self):
        self.attempt('reader')
        self.assertEqual(self.attempt('reader', 'valid-pass').status_code, 302)
        self.assertFalse(LoginLimit.objects.exists())
        self.block('missing')
        self.assertNotEqual(LoginLimit.objects.get().key, 'missing')
        self.block('reader')
        self.assertEqual(self.attempt('reader', 'valid-pass').status_code, 429)
