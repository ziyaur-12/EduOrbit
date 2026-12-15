import re
from datetime import timedelta
from unittest.mock import patch

from django.contrib.auth.models import User
from django.core import mail
from django.test import Client, TestCase
from django.utils import timezone

from .models import LoginChallenge, Profile


class AdminLoginTests(TestCase):
    url = '/accounts/login/'
    verify = '/accounts/login/code/'
    credentials = {'username': 'owner', 'password': 'Test-only-394'}

    def setUp(self):
        self.owner = User.objects.create_superuser(email='owner@example.org', **self.credentials)

    def start(self):
        self.assertRedirects(self.client.post(self.url, self.credentials), self.verify)
        self.assertEqual(mail.outbox[-1].to, [self.owner.email])
        return re.search(r'code is ([0-9]{6})', mail.outbox[-1].body)[1]

    def test_owner(self):
        code = self.start()
        self.assertNotIn('_auth_user_id', self.client.session)
        for url in ('/dashboard/', '/admin/', '/accounts/manage/'):
            self.assertEqual(self.client.get(url).status_code, 302)
        self.assertEqual(Client().post(self.verify, {'code': code}).status_code, 302)
        self.assertRedirects(self.client.post(self.verify, {'code': code}), '/dashboard/')
        self.assertEqual(self.client.get('/admin/').status_code, 200)
        self.assertFalse(LoginChallenge.objects.get().digest)
        self.client.logout()
        self.assertRedirects(self.client.post(self.verify, {'code': code}), self.url)

    def test_admin_route_and_old_session(self):
        self.client.post('/admin/login/', self.credentials)
        self.assertNotIn('_auth_user_id', self.client.session)
        self.client.force_login(self.owner)
        self.assertRedirects(self.client.get('/admin/'), self.url)

    def test_principal(self):
        self.owner.is_superuser = self.owner.is_staff = False
        self.owner.save()
        Profile.objects.create(user=self.owner, role='principal')
        code = self.start()
        self.client.post(self.verify, {'code': code})
        self.assertRedirects(self.client.get('/dashboard/'), '/accounts/password/')

    def age(self, minutes):
        LoginChallenge.objects.update(sent_at=timezone.now() - timedelta(minutes=minutes))

    @patch('accounts.login_otp.generate_code', side_effect=['001234', '999999'])
    def test_resend_expiry(self, generate):
        first = self.start()
        self.assertContains(self.client.post(self.verify, {'resend': '1'}), 'wait one minute')
        self.age(2)
        self.assertRedirects(self.client.post(self.verify, {'resend': '1'}), self.verify)
        self.assertEqual(len(mail.outbox), 2)
        self.assertContains(self.client.post(self.verify, {'code': first}), 'Invalid')
        self.age(6)
        self.assertContains(self.client.post(self.verify, {'code': '999999'}), 'Invalid')
        self.assertNotIn('_auth_user_id', self.client.session)

    def test_attempt_limit(self):
        code = self.start()
        wrong = '000000' if code != '000000' else '111111'
        for _ in range(5):
            self.client.post(self.verify, {'code': wrong})
        self.assertContains(self.client.post(self.verify, {'code': code}), 'Invalid')
        self.assertNotIn('_auth_user_id', self.client.session)

    def test_email_changed(self):
        code = self.start()
        self.owner.email = 'changed@example.org'
        self.owner.save()
        self.assertContains(self.client.post(self.verify, {'code': code}), 'Invalid')

    def test_missing_email_and_provider_failure(self):
        with self.assertLogs('accounts.login_otp', level='ERROR'), patch('accounts.login_otp.send_mail', side_effect=OSError):
            self.assertContains(self.client.post(self.url, self.credentials), 'Could not send')
        self.owner.email = ''
        self.owner.save()
        self.assertContains(self.client.post(self.url, self.credentials), 'valid email')
        self.assertNotIn('_auth_user_id', self.client.session)
