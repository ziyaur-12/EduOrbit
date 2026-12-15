from accounts.testing import verified_login
from django.test import TestCase
from .models import Student


class Students(TestCase):
    def setUp(self):
        from django.contrib.auth.models import User
        verified_login(self.client, User.objects.create_superuser('admin'))
        from courses.models import Course
        course = Course.objects.create(name='Math')
        self.data = dict(name='Asha', roll_number='R1', email='a@example.org',
                         phone='9876543210', gender='Female', address='Delhi', course_name=course.name)
        self.first = Student.objects.create(course=course, **{
            k: v for k, v in self.data.items() if k != 'course_name'
        })
        self.second = dict(self.data, name='Dev', roll_number='R2', email='d@example.org')

    def test_crud(self):
        self.client.post('/add-student/', self.second)
        student = Student.objects.get(roll_number='R2')
        self.assertContains(self.client.get('/students/'), 'Dev')
        self.client.post(f'/edit-student/{student.pk}/', dict(self.second, name='David'))
        student.refresh_from_db()
        self.assertEqual(student.name, 'David')
        url = f'/delete-student/{student.pk}/'
        self.assertContains(self.client.get(url), 'Confirm delete')
        self.assertEqual(Student.objects.count(), 2)
        self.client.post(url)
        self.assertEqual(Student.objects.get(), self.first)

    def test_validation_search(self):
        for q in ('ash', 'r1', 'a@ex'):
            self.assertContains(self.client.get('/search/', {'q': q}), 'Asha')
        self.assertContains(self.client.get('/search/?q=xyz'), 'No matching')
        for changes in ({'name': ''}, {'email': 'bad'}, {'phone': 'abc'}, {'gender': 'bad'}):
            self.assertTrue(self.client.post('/add-student/', dict(self.second, **changes)).context['form'].errors)
        for changes in ({'email': 'A@example.org'}, {'roll_number': 'r1'}):
            self.assertContains(self.client.post('/add-student/', dict(self.second, **changes)), 'Already registered')
        obj = Student.objects.create(course=self.first.course, **{
            k: v for k, v in self.second.items() if k != 'course_name'
        })
        self.assertContains(self.client.post(f'/edit-student/{obj.pk}/', self.data), 'Already registered', count=2)

    def test_dashboard(self):
        import re
        response = self.client.get('/dashboard/')
        self.assertEqual(response.context['total_students'], 1)
        for url in re.findall('href="(/[^"]*)"', response.content.decode()):
            if not url.startswith('/static/'):
                self.assertEqual(self.client.get(url).status_code, 200)
        self.assertNotContains(self.client.get('/students/?gender=Male'), 'Asha')
        self.assertContains(self.client.get(f'/students/{self.first.pk}/'), 'Delhi')

    def test_missing_records(self):
        for url in ('/students/999/', '/edit-student/999/', '/delete-student/999/',
                    '/courses/999/edit/', '/teachers/999/delete/', '/attendance/999/edit/'):
            self.assertEqual(self.client.get(url).status_code, 404)

    def test_counts_and_protected_course(self):
        self.client.post('/add-student/', self.second)
        self.assertEqual(self.client.get('/dashboard/').context['total_students'], 2)
        url = f'/courses/{self.first.course_id}/delete/'
        self.assertContains(self.client.post(url, follow=True), 'Reassign enrolled')
        self.client.post(f'/delete-student/{self.first.pk}/')
        self.assertEqual(self.client.get('/dashboard/').context['total_students'], 1)

    def test_csrf(self):
        from django.test import Client
        from django.contrib.auth.models import User
        client = Client(enforce_csrf_checks=True)
        verified_login(client, User.objects.get(username='admin'))
        self.assertEqual(client.post(f'/delete-student/{self.first.pk}/').status_code, 403)

    def test_school_class_and_optional_email(self):
        from courses.models import Course
        data = dict(self.second, course_name=' Class 5 A ', email='')
        self.assertRedirects(self.client.post('/add-student/', data), '/students/')
        url = f'/edit-student/{self.first.pk}/'
        self.assertContains(self.client.get(url), 'value="Math"')
        self.assertRedirects(self.client.post(url, dict(self.data, course_name='class 5 a', email='')), '/students/')
        course = Course.objects.get(name='Class 5 A')
        self.assertEqual(Student.objects.filter(email__isnull=True, course=course).count(), 2)
        self.assertContains(self.client.get('/attendance/'), 'Class 5 A')
        self.client.post('/add-student/', dict(data, course_name='Unused', phone='bad'))
        self.assertFalse(Course.objects.filter(name='Unused').exists())

    def test_course_permissions(self):
        from django.contrib.auth.models import User, Permission
        user = User.objects.create_user('registrar')
        user.user_permissions.set(Permission.objects.filter(codename__in=['view_student', 'add_student']))
        self.client.force_login(user)
        self.assertEqual(self.client.post('/add-student/', self.second).status_code, 403)
