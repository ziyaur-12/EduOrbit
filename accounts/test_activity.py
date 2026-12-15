from django.contrib.auth.models import User
from django.test import TestCase
from django.utils.timezone import localdate

from .models import Activity, Profile, School
from .testing import verified_login


class ActivityTests(TestCase):
    url = '/accounts/activity/'

    def setUp(self):
        self.owner = User.objects.create_superuser('owner')
        verified_login(self.client, self.owner)

    def test_visibility_and_filter(self):
        other = School.objects.create(name='Separate')
        Activity.objects.create(school=other, actor='private', category='account', action='Hidden')
        self.assertContains(self.client.get(self.url), 'Signed in')
        self.assertNotContains(self.client.get(self.url), 'Hidden')
        principal = User.objects.create_user('head')
        Profile.objects.create(user=principal, role='principal', school=other, must_change_password=False)
        verified_login(self.client, principal)
        response = self.client.get(self.url, {'q': 'priv', 'day': localdate(), 'category': 'account'})
        self.assertContains(response, 'Hidden')
        self.assertNotContains(self.client.get(self.url), 'owner')
        self.assertNotContains(self.client.get(self.url, {'category': 'access'}), 'Hidden')
        self.assertEqual(self.client.post(self.url).status_code, 405)

    def test_permissions(self):
        for role in ('parent', 'teacher', 'student'):
            user = User.objects.create_user(role)
            Profile.objects.create(user=user, role=role, must_change_password=False)
            self.client.force_login(user)
            self.assertEqual(self.client.get(self.url).status_code, 403)

    def test_toggle_and_sign_out(self):
        pupil = User.objects.create_user('learner', email='private@example.org')
        profile = Profile.objects.create(user=pupil, role='student')
        self.client.post(f'/accounts/manage/{profile.pk}/toggle/')
        response = self.client.get(self.url, {'q': 'learner'})
        self.assertContains(response, 'Deactivated')
        self.assertNotContains(response, pupil.email)
        self.client.post('/accounts/logout/')
        self.assertEqual(Activity.objects.first().action, 'Signed out')
