import json
import re
from datetime import timedelta
from unittest.mock import patch

from django.contrib.auth.models import User
from django.core import mail
from django.test import Client, TestCase, override_settings
from django.utils import timezone

from .models import Recovery
from .recovery import deliver


class RecoveryTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user('reader', 'reader@example.org', 'old-pass123')
        worker = patch('accounts.recovery.mailer.submit', side_effect=lambda fn, *args: fn(*args))
        worker.start()
        self.addCleanup(worker.stop)

    def send(self, url='/accounts/reset/', email='reader@example.org'):
        with self.captureOnCommitCallbacks(execute=True):
            return self.client.post(url, {'email': email})

    def code(self):
        return re.search(r'Reset code: ([0-9]{6})', mail.outbox[-1].body)[1]

    def verify(self, code):
        return self.client.post('/accounts/reset/sent/', {'code': code})

    def test_username(self):
        self.assertContains(self.client.get('/accounts/login/'), 'Forgot username?')
        self.assertNotContains(self.send('/accounts/username/'), 'reader')
        self.assertIn('username is reader', mail.outbox[0].body)
        self.assertNotIn('Reset code', mail.outbox[0].body)
        self.assertEqual(mail.outbox[0].to, [self.user.email])

        self.send()
        self.assertEqual(len(mail.outbox), 2)
        self.assertIn('Reset code', mail.outbox[-1].body)

    def test_reset(self):
        password = 'New-demo-pass-752'
        url = '/accounts/reset/password/'
        data = {'new_password1': password, 'new_password2': password}
        self.assertRedirects(self.send(email='unknown@example.org'), '/accounts/reset/sent/')
        self.assertRedirects(self.send(), '/accounts/reset/sent/')
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn('username is reader', mail.outbox[0].body)
        code = self.code()
        self.assertRedirects(self.client.post(url, data), '/accounts/reset/')
        self.assertContains(Client().post('/accounts/reset/sent/', {'code': code}), 'Invalid')
        self.assertRedirects(self.verify(code), url)
        self.assertContains(self.verify(code), 'Invalid')
        from .login_limit import login_key
        from .models import LoginLimit
        LoginLimit.objects.create(key=login_key('reader'), failures=5,
                                  expires=timezone.now() + timedelta(minutes=15))
        self.assertRedirects(self.client.post(url, data), '/accounts/reset/complete/')
        self.assertFalse(LoginLimit.objects.exists())
        self.assertRedirects(self.client.post(url, data), '/accounts/reset/')
        self.assertTrue(self.client.login(username='reader', password=password))

    def test_limits(self):
        self.send()
        self.send()
        self.assertEqual(len(mail.outbox), 1)
        code = self.code()
        for _ in range(5):
            self.assertContains(self.verify('111111' if code != '111111' else '222222'), 'Invalid')
        self.assertContains(self.verify(code), 'Invalid')

    def test_expired_and_changed(self):
        self.send()
        Recovery.objects.update(expires=timezone.now() - timedelta(minutes=1))
        self.assertContains(self.verify(self.code()), 'Invalid')
        Recovery.objects.update(last_sent=timezone.now() - timedelta(minutes=2))
        self.send()
        self.assertEqual(len(mail.outbox), 2)
        self.user.email = 'other@example.org'
        self.user.save()
        self.assertContains(self.verify(self.code()), 'Invalid')

    @override_settings(EMAIL_BACKEND='accounts.mail.BrevoBackend', BREVO_API_KEY='test',
                       DEFAULT_FROM_EMAIL='school@example.org')
    @patch('accounts.mail.urlopen')
    def test_api(self, post):
        post.return_value.__enter__.return_value.status = 201
        deliver('Test', 'Text', self.user.email)
        request = post.call_args.args[0]
        self.assertEqual(request.full_url, 'https://api.brevo.com/v3/smtp/email')
        self.assertEqual(json.loads(request.data)['to'], [{'email': self.user.email}])
