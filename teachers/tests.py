from accounts.testing import verified_login
from django.contrib.auth.models import User
from django.test import TestCase
from .models import Teacher


class Catalog(TestCase):
    def test_records(self):
        verified_login(self.client, User.objects.create_superuser('admin'))
        data = dict(name='Math', email='t@example.org', subject='Physics')
        self.assertRedirects(self.client.post('/teachers/add/', data), '/teachers/')
        self.assertEqual(self.client.post('/teachers/add/', data).status_code, 200)
        item = Teacher.objects.get()
        url = f'/teachers/{item.pk}/'
        self.assertContains(self.client.get(url + 'edit/'), 'Math')
        self.client.post(url + 'edit/', dict(data, name='Science'))
        self.assertContains(self.client.get('/teachers/?q=sci'), 'Science')
        self.assertContains(self.client.get(url + 'delete/'), 'Confirm delete')
        self.client.post(url + 'delete/')
        self.assertFalse(Teacher.objects.exists())
