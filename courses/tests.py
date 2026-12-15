from accounts.testing import verified_login
from django.contrib.auth.models import User
from django.test import TestCase
from .models import Course


class Catalog(TestCase):
    def test_records(self):
        verified_login(self.client, User.objects.create_superuser('admin'))
        data = dict(name='Math')
        self.assertRedirects(self.client.post('/courses/add/', data), '/courses/')
        self.assertEqual(self.client.post('/courses/add/', data).status_code, 200)
        item = Course.objects.get()
        url = f'/courses/{item.pk}/'
        self.assertContains(self.client.get(url + 'edit/'), 'Math')
        self.client.post(url + 'edit/', dict(data, name='Science'))
        self.assertContains(self.client.get('/courses/?q=sci'), 'Science')
        self.assertContains(self.client.get(url + 'delete/'), 'Confirm delete')
        self.client.post(url + 'delete/')
        self.assertFalse(Course.objects.exists())
