from accounts.testing import verified_login
from django.test import TestCase
from django.contrib.auth.models import User
from students.models import Student
from courses.models import Course
from .models import Attendance


class Roster(TestCase):
    def setUp(self):
        verified_login(self.client, User.objects.create_superuser('admin'))
        self.course = Course.objects.create(name='Math')
        self.student = Student.objects.create(name='Dev', roll_number='A1', course=self.course)
        self.data = dict(student=self.student.pk, date='2026-01-01', status='P')

    def test_history(self):
        self.assertRedirects(self.client.post('/attendance/mark/', self.data), '/attendance/')
        self.assertContains(self.client.post('/attendance/mark/', self.data), 'already marked')
        mark = Attendance.objects.get()
        self.client.post(f'/attendance/{mark.pk}/edit/', dict(self.data, status='A'))
        self.assertContains(self.client.get('/attendance/'), 'Absent 1')
        self.assertContains(self.client.get('/attendance/?start=2026-02-01'), 'No marks')
