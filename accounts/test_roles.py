from accounts.testing import verified_login
from django.contrib.auth.models import User, Permission
from django.test import TestCase

from attendance.models import Attendance
from courses.models import Course
from students.models import Student
from teachers.models import Teacher
from .models import Profile


class Roles(TestCase):
    def setUp(self):
        self.a = Course.objects.create(name='A')
        self.b = Course.objects.create(name='B')
        self.one = Student.objects.create(name='One', roll_number='R1', course=self.a)
        self.two = Student.objects.create(name='Hidden', roll_number='R2', course=self.b)
        self.mark = Attendance.objects.create(student=self.two, date='2026-12-01', status='A')
        self.data = dict(date='2026-12-02', status='P', student=self.one.pk)

    def login(self, role, **links):
        user = User.objects.create_user(role)
        profile = Profile.objects.create(user=user, role=role, must_change_password=False, **links)
        verified_login(self.client, user)
        return profile

    def test_read_only(self):
        for kind in ('student', 'parent'):
            p = self.login(kind, **({'student': self.one} if kind == 'student' else {}))
            if kind == 'parent':
                p.children.add(self.one)
            p.user.user_permissions.add(Permission.objects.get(codename='add_attendance'))
            for url in ('/accounts/manage/', '/accounts/manage/new/teacher/', '/attendance/sheet/?export=csv'):
                self.assertEqual(self.client.get(url).status_code, 403)
            for url in ('/attendance/mark/', f'/attendance/{self.mark.pk}/edit/', '/add-student/'):
                self.assertEqual(self.client.post(url, self.data).status_code, 403)
            for url in ('/attendance/', '/reports/', '/reports/?export=csv', '/dashboard/'):
                self.assertNotContains(self.client.get(url), 'Hidden')
            self.assertContains(self.client.get('/reports/?export=csv'), 'R1,One')
            self.assertNotContains(self.client.get(f'/reports/?student={self.two.pk}'), 'Hidden')
            self.assertEqual(self.client.get('/students/').status_code, 403)
        self.assertEqual(Attendance.objects.count(), 1)

    def test_teacher(self):
        teacher = Teacher.objects.create(name='Alex', email='alex@example.org')
        profile = self.login('teacher', teacher=teacher)
        profile.classes.add(self.a)
        self.assertRedirects(self.client.post('/attendance/mark/', self.data), '/attendance/')
        self.assertEqual(self.client.get(f'/students/{self.two.pk}/').status_code, 404)
        self.assertEqual(self.client.post(f'/attendance/{self.mark.pk}/edit/', self.data).status_code, 404)
        response = self.client.post('/attendance/mark/', dict(self.data, student=self.two.pk))
        self.assertIn('student', response.context['form'].errors)
        self.assertEqual(Attendance.objects.count(), 2)
        self.assertNotContains(self.client.get('/students/'), 'Hidden')
        self.assertEqual(self.client.get('/add-student/').status_code, 403)

    def test_first_login(self):
        user = User.objects.create_user('new', password='Temp-example-837')
        Profile.objects.create(user=user, role='student', student=self.one)
        self.client.force_login(user)
        self.assertTemplateUsed(self.client.get('/'), 'landing.html')
        self.assertRedirects(self.client.get('/dashboard/'), '/accounts/password/')
        self.assertRedirects(self.client.get('/reports/'), '/accounts/password/')
        self.assertRedirects(self.client.post('/accounts/password/', dict(
            old_password='Temp-example-837', new_password1='Final-example-209',
            new_password2='Final-example-209')), '/dashboard/')
        self.assertEqual(self.client.get('/reports/').status_code, 200)

    def test_schools_are_separate(self):
        from .models import School
        school = School.objects.create(name='Second')
        other = Course.objects.create(name='A', school=school)
        student = Student.objects.create(name='OtherSchool', roll_number='R1', school=school, course=other)
        profile = self.login('principal', school=school)
        self.assertContains(self.client.get('/students/'), 'OtherSchool')
        self.assertNotContains(self.client.get('/reports/?export=csv'), 'R1,One')
        self.assertEqual(self.client.get(f'/edit-student/{self.one.pk}/').status_code, 404)
        self.assertEqual(self.client.get(f'/courses/{self.a.pk}/edit/').status_code, 404)
        self.assertEqual(self.client.get('/dashboard/').context['total_students'], 1)
        self.assertIn('student', self.client.post('/attendance/mark/', self.data).context['form'].errors)
        self.client.post('/courses/add/', {'name': 'B'})
        self.assertTrue(Course.objects.filter(name='B', school=school).exists())

    def test_issue_accounts(self):
        self.login('principal')
        self.assertRedirects(self.client.get('/admin/auth/user/add/'), '/dashboard/')
        self.assertEqual(self.client.post('/accounts/manage/new/principal/').status_code, 403)
        url = '/accounts/manage/new/student/'
        data = dict(username='pupil', student=self.one.pk, password1='Example-341-school',
                    password2='Example-341-school', is_staff='on', is_superuser='on', role='principal')
        self.assertRedirects(self.client.post(url, data), '/accounts/manage/')
        p = Profile.objects.get(user__username='pupil')
        self.assertTrue(p.must_change_password)
        self.assertEqual(p.role, 'student')
        self.assertFalse(p.user.is_staff)
        self.assertFalse(p.user.is_superuser)
        self.assertRedirects(self.client.post(f'/accounts/manage/{p.pk}/toggle/'), '/accounts/manage/')
        self.assertFalse(User.objects.get(pk=p.user_id).is_active)
        self.login('parent')
        self.assertEqual(self.client.get('/accounts/manage/').status_code, 403)
        self.assertEqual(self.client.post(url, data).status_code, 403)

    def test_principal_creation(self):
        owner = User.objects.create_superuser('owner', 'owner@example.org', 'Owner-934-test')
        verified_login(self.client, owner)
        url = '/accounts/manage/new/principal/'
        data = dict(first_name='School Head', username='head', password1='Example-341-school',
                    password2='Example-341-school', admin_password='Owner-934-test')
        self.assertContains(self.client.get('/accounts/manage/'), 'Create principal account')
        self.assertIn('email', self.client.post(url, data).context['account'].errors)
        data['email'] = 'head@example.org'
        self.assertEqual(self.client.post(url, dict(data, admin_password='wrong')).status_code, 200)
        self.assertFalse(User.objects.filter(username='head').exists())
        self.assertRedirects(self.client.post(url, data), '/accounts/manage/')
        head = Profile.objects.get(user__username='head')
        self.assertEqual(head.role, 'principal')
        self.assertEqual(head.user.get_full_name(), 'School Head')
        self.assertFalse(head.user.is_staff or head.user.is_superuser)
        self.assertTrue(head.must_change_password)
        self.assertContains(self.client.get('/accounts/manage/'), 'School Head')
        self.login('principal')
        self.assertNotContains(self.client.get('/accounts/manage/'), 'School Head')
        for action in ('reset/', 'email/', 'toggle/', ''):
            self.assertEqual(self.client.post(f'/accounts/manage/{head.pk}/{action}').status_code, 404)

    def test_assisted_reset(self):
        actor = self.login('principal').user
        actor.set_password('Confirm-198-school')
        actor.save()
        verified_login(self.client, actor)
        pupil = User.objects.create_user('pupil', password='Original-175')
        profile = Profile.objects.create(user=pupil, role='student', student=self.one,
                                         must_change_password=False)
        url = f'/accounts/manage/{profile.pk}/'
        self.assertContains(self.client.get('/accounts/manage/?q=R1'), 'pupil')
        self.assertNotContains(self.client.get('/accounts/manage/?q=R2'), 'pupil')
        self.assertContains(self.client.post(url+'reset/', {'admin_password': 'wrong'}), 'Check your')
        pupil.refresh_from_db()
        self.assertTrue(pupil.check_password('Original-175'))
        confirm = dict(admin_password='Confirm-198-school')
        response = self.client.post(url+'reset/', confirm)
        temporary = response.context['temporary']
        self.assertIn('no-store', response['Cache-Control'])
        self.assertNotContains(self.client.get(url+'reset/'), temporary)
        pupil.refresh_from_db()
        self.assertFalse(pupil.check_password('Original-175'))
        self.assertTrue(self.client.login(username='pupil', password=temporary))
        self.assertRedirects(self.client.get('/dashboard/'), '/accounts/password/')
        verified_login(self.client, actor)
        self.assertRedirects(self.client.post(url+'email/', dict(confirm, email='kid@example.org')),
                             '/accounts/manage/')
        pupil.refresh_from_db()
        self.assertEqual(pupil.email, 'kid@example.org')
        self.client.force_login(pupil)
        self.assertRedirects(self.client.post('/accounts/password/', dict(
            old_password=temporary, new_password1='Final-example-209',
            new_password2='Final-example-209')), '/dashboard/')
        self.assertEqual(self.client.post(url+'reset/', confirm).status_code, 403)

    def test_required_recovery_addresses(self):
        self.login('principal')
        for kind in ('parent', 'teacher'):
            response = self.client.post(f'/accounts/manage/new/{kind}/', {})
            self.assertIn('email', response.context['account'].errors)
        response = self.client.post('/accounts/settings/', {'email': ''})
        self.assertIn('email', response.context['form'].errors)

    def test_class_assignment(self):
        self.login('principal')
        teacher = Teacher.objects.create(name='Tutor', email='t@example.org')
        data = dict(username='tutor', email='t@example.org', teacher=teacher.pk, classes=[self.a.pk],
                    password1='Example-341-school', password2='Example-341-school')
        self.assertRedirects(self.client.post('/accounts/manage/new/teacher/', data), '/accounts/manage/')
        profile = Profile.objects.get(user__username='tutor')
        profile.must_change_password = False
        profile.save()
        self.client.force_login(profile.user)
        self.assertEqual(list(self.client.get('/dashboard/').context['classes']), [self.a])
        self.assertEqual(self.client.get(f'/students/?course={self.b.pk}').status_code, 404)
        self.assertEqual(self.client.post(f'/accounts/manage/{profile.pk}/', {'classes': [self.b.pk]}).status_code, 403)

    def test_bulk(self):
        teacher = Teacher.objects.create(name='Alex', email='alex@example.org')
        profile = self.login('teacher', teacher=teacher)
        profile.classes.add(self.a)
        extra = Student.objects.create(name='More', roll_number='R3', course=self.a)
        url = '/attendance/class/'
        data = {'course': self.a.pk, 'date': '2026-01-01', f'status_{self.one.pk}': 'P'}
        self.assertContains(self.client.post(url, data), 'for every student')
        self.assertEqual(Attendance.objects.count(), 1)
        data[f'status_{extra.pk}'] = 'A'
        self.assertRedirects(self.client.post(url, data), '/attendance/')
        data[f'status_{extra.pk}'] = 'P'
        self.assertRedirects(self.client.post(url, data), '/attendance/')
        self.assertEqual(Attendance.objects.filter(status='P').count(), 2)
        self.client.post(url, {'course': self.b.pk, 'date': '2026-01-01', f'status_{self.two.pk}': 'P'})
        self.assertEqual(Attendance.objects.count(), 3)
        for kind in ('student', 'parent'):
            self.login(kind)
            self.assertEqual(self.client.post(url, data).status_code, 403)

    def test_student_calendar(self):
        self.login('student', student=self.one)
        for day, status in [(1, 'P'), (2, 'A')]:
            Attendance.objects.create(student=self.one, date=f'2026-12-0{day}', status=status)
        response = self.client.get('/dashboard/?month=2026-12&child=' + str(self.two.pk))
        self.assertContains(response, '50%')
        self.assertNotContains(response, 'Hidden')
        self.assertEqual(self.client.get('/dashboard/?month=2026-11').context['total'], 0)

    def test_family(self):
        self.login('principal')
        extra = Student.objects.create(name='Sibling', roll_number='R3', course=self.a)
        data = dict(username='family', email='family@example.org', children=[self.one.pk, extra.pk],
                    password1='Example-341-school', password2='Example-341-school')
        self.assertRedirects(self.client.post('/accounts/manage/new/parent/', data), '/accounts/manage/')
        parent = Profile.objects.get(user__username='family')
        parent.must_change_password = False
        parent.save()
        self.client.force_login(parent.user)
        response = self.client.get(f'/dashboard/?child={extra.pk}')
        self.assertEqual(response.context['student'], extra)
        self.assertContains(response, 'Parent dashboard')
        self.assertNotContains(response, 'Hidden')
        self.assertEqual(self.client.get(f'/dashboard/?child={self.two.pk}').status_code, 404)
        self.assertNotContains(self.client.get('/reports/?export=csv'), 'Hidden')

    def test_admin_sections(self):
        from django.utils.timezone import localdate
        today = localdate()
        self.login('principal')
        self.one.section = 'X'
        self.one.save()
        Student.objects.create(course=self.a, section='Y', name='Separate', roll_number='R3')
        Attendance.objects.create(student=self.one, date=today, status='P')
        sections = self.client.get('/dashboard/').context['sections']
        first = next(row for row in sections if row['section'] == 'X')
        self.assertEqual((first['total'], first['present'], first['pending']), (1, 1, 0))
        self.assertEqual(next(row for row in sections if row['section'] == 'Y')['pending'], 1)
        params = dict(course=self.a.pk, section='X', month=today.strftime('%Y-%m'))
        url = '/attendance/sheet/'
        response = self.client.get(url, params)
        self.assertEqual(response.context['rows'][0][1][today.day-1], 'P')
        self.assertNotContains(response, 'Separate')
        csv = self.client.get(url, dict(params, export='csv'))
        self.assertContains(csv, 'One,R1,A,X')
        self.assertNotContains(csv, 'Separate')
        self.assertEqual(len(self.client.get(url, {'month': '2024-02'}).context['days']), 29)
        self.assertContains(self.client.get(url, {'month':'2026-12'}), 'Separate')

    def test_role_landing(self):
        for kind in ('student', 'parent'):
            user = User.objects.create_user(kind, password='test-only-843')
            profile = Profile.objects.create(user=user, role=kind, must_change_password=False,
                                             student=self.one if kind == 'student' else None)
            if kind == 'parent':
                profile.children.add(self.one)
            response = self.client.post('/accounts/login/?next=/accounts/manage/', {
                'username': kind, 'password': 'test-only-843', 'next': '/accounts/manage/'}, follow=True)
            self.assertContains(response, kind.title() + ' dashboard')
            self.assertNotContains(response, '/accounts/manage/')
            self.assertNotContains(response, 'Hidden')
            self.assertIn('no-store', response.headers['Cache-Control'])
            self.client.logout()
