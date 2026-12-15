from accounts.testing import verified_login
from django.contrib.auth.models import User, Permission
from django.test import TestCase


class Access(TestCase):
    def test_admin_user_creation_requires_superuser(self):
        url = '/admin/auth/user/add/'
        self.assertRedirects(self.client.get(url), '/accounts/login/?next=' + url)
        staff = User.objects.create_user('staff', is_staff=True)
        staff.user_permissions.add(Permission.objects.get(codename='add_user'))
        self.client.force_login(staff)
        self.assertRedirects(self.client.get(url), '/dashboard/')
        self.assertRedirects(self.client.post(url, {'username': 'another'}), '/dashboard/')
        self.assertFalse(User.objects.filter(username='another').exists())
        verified_login(self.client, User.objects.create_superuser('owner'))
        self.assertEqual(self.client.get(url).status_code, 200)

    def test_landing(self):
        response = self.client.get('/')
        self.assertTemplateUsed(response, 'landing.html')
        self.assertContains(response, '/accounts/login/')
        self.assertNotContains(response, '/accounts/manage/')
        self.assertNotContains(response, 'portrait.jpg')

    def test_preview_while_signed_in(self):
        verified_login(self.client, User.objects.create_superuser('owner'))
        self.assertContains(self.client.get('/'), '/dashboard/')
        preview = self.client.get('/welcome/')
        self.assertContains(preview, 'Every student')
        self.assertNotContains(preview, 'owner')
        self.assertTemplateUsed(self.client.get('/dashboard/'), 'students/home.html')

    def test_public_signup_closed(self):
        self.assertNotContains(self.client.get('/accounts/login/'), '/accounts/signup/')
        self.assertEqual(self.client.post('/accounts/signup/').status_code, 404)
        self.assertFalse(User.objects.exists())

    def test_access(self):
        for url in ('/dashboard/', '/students/', '/search/', '/add-student/', '/edit-student/1/', '/delete-student/1/'):
            self.assertRedirects(self.client.get(url), '/accounts/login/?next=' + url)
        user = User.objects.create_user('reader', password='example123')
        user.user_permissions.add(Permission.objects.get(codename='view_student'))
        self.assertRedirects(self.client.post('/accounts/login/', {'username': 'reader', 'password': 'example123'}), '/dashboard/')
        self.assertEqual(self.client.get('/students/').status_code, 403)
        for url in ('/add-student/', '/edit-student/1/', '/delete-student/1/'):
            self.assertEqual(self.client.post(url).status_code, 403)
        self.assertRedirects(self.client.post('/accounts/logout/'), '/accounts/login/')
        self.assertContains(self.client.get('/'), 'Every student')

    def test_profile(self):
        user = User.objects.create_user('reader', password='example123')
        self.client.force_login(user)
        self.assertRedirects(self.client.post('/accounts/settings/', {'first_name': 'Dev'}), '/accounts/settings/')
        user.refresh_from_db()
        self.assertEqual(user.first_name, 'Dev')
        self.assertRedirects(self.client.post('/accounts/password/', {
            'old_password': 'example123', 'new_password1': 'New-example-674', 'new_password2': 'New-example-674'
        }), '/dashboard/')
        for url in ('/students/', '/teachers/', '/courses/', '/attendance/', '/reports/'):
            self.assertEqual(self.client.get(url).status_code, 403)

    def test_missing_sender(self):
        from unittest.mock import patch
        with patch('accounts.recovery.get_connection', side_effect=OSError):
            response = self.client.post('/accounts/reset/', {'email': 'reader@example.org'})
        self.assertContains(response, 'Email service unavailable')

    def test_gmail_setup(self):
        from tempfile import TemporaryDirectory
        from pathlib import Path
        from unittest.mock import patch
        from django.core.management import call_command
        from .mail import PortalSMTP
        with TemporaryDirectory() as folder:
            path = Path(folder) / 'gmail.json'
            with self.settings(EMAIL_HOST_USER='', EMAIL_HOST='smtp.gmail.com'), \
                    patch('accounts.management.commands.setup_gmail.CONFIG', path), \
                    patch('accounts.mail.CONFIG', path), \
                    patch('builtins.input', return_value='sender@example.org'), \
                    patch('accounts.management.commands.setup_gmail.getpass', return_value='a' * 16), \
                    patch('accounts.mail.PortalSMTP.open') as opened:
                call_command('setup_gmail')
                opened.assert_called_once()
                self.assertEqual(PortalSMTP().username, 'sender@example.org')
