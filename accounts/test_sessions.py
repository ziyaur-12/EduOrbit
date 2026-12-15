from datetime import timedelta
from unittest.mock import patch

from django.conf import settings
from django.contrib.auth.models import User
from django.test import TestCase
from django.utils import timezone

from .testing import verified_login


class SessionTimeoutTests(TestCase):
    def test_admin_session_renews_and_expires_after_inactivity(self):
        verified_login(self.client, User.objects.create_superuser('owner'))
        start = timezone.now()
        for elapsed in (timedelta(minutes=30), timedelta(hours=23), timedelta(hours=46)):
            with patch('django.utils.timezone.now', return_value=start + elapsed):
                response = self.client.get('/dashboard/')
                self.assertEqual(response.status_code, 200)
                cookie = response.cookies[settings.SESSION_COOKIE_NAME]
                self.assertEqual(int(cookie['max-age']), 86400)
        with patch('django.utils.timezone.now', return_value=start + timedelta(hours=70)):
            self.assertRedirects(self.client.get('/dashboard/'), '/accounts/login/?next=/dashboard/')
