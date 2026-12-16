import sqlite3

from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings

from courses.models import Course
from students.models import Student
from school_backup import decrypt
from .models import Backup, Profile
from .testing import verified_login


@override_settings(PASSWORD_HASHERS=['django.contrib.auth.hashers.MD5PasswordHasher'])
class BackupTests(TestCase):
    url = '/accounts/backups/'
    password = 'test-owner-123'
    phrase = 'example-test-phrase-123'

    def setUp(self):
        user = User.objects.create_superuser('owner', password=self.password)
        verified_login(self.client, user)
        self.student = Student.objects.create(name='Test Child', roll_number='R10',
                                              course=Course.objects.create(name='Sixth'))
        self.create = {'action': 'create', 'new-admin_password': self.password,
                       'new-passphrase': self.phrase, 'new-confirm': self.phrase}

    def test_access(self):
        for role in ['principal', 'teacher', 'student', 'parent']:
            user = User.objects.create_user(role)
            Profile.objects.create(user=user, role=role, must_change_password=False)
            verified_login(self.client, user)
            self.assertEqual(self.client.get(self.url).status_code, 403)
            self.assertEqual(self.client.post(self.url, self.create).status_code, 403)
            self.assertEqual(self.client.get(self.url+'1/download/').status_code, 403)
        self.assertFalse(Backup.objects.exists())

    def test_create_and_restore(self):
        self.assertContains(self.client.get('/dashboard/'), self.url)
        self.assertRedirects(self.client.post(self.url, self.create), self.url)
        backup = Backup.objects.get()
        response = self.client.get(f'{self.url}{backup.pk}/download/')
        self.assertIn('no-store', response['Cache-Control'])
        self.assertNotIn(b'Test Child', response.content)
        self.assertIn(b'Test Child', decrypt(response.content, self.phrase))
        data = {'open-admin_password': self.password, 'open-passphrase': self.phrase}
        upload = SimpleUploadedFile('old.eduorbit', response.content)
        preview = self.client.post(self.url, {**data, 'action': 'preview', 'open-archive': upload})
        self.assertContains(preview, 'Test Child')
        self.assertNotContains(preview, self.phrase)
        self.assertNotContains(preview, self.password)
        data.update({'open-saved': backup.pk, 'action': 'preview'})
        self.assertContains(self.client.post(self.url, {**data, 'open-passphrase': 'wrong-passphrase-here'}),
                            'Check the backup passphrase')
        data['action'] = 'sqlite'
        self.assertContains(self.client.post(self.url, data), 'Confirm before restoring')
        Student.objects.update(name='Changed')
        result = self.client.post(self.url, {**data, 'open-confirm_restore': 'on'})
        self.assertEqual(result['Content-Type'], 'application/octet-stream')
        db = sqlite3.connect(':memory:')
        try:
            db.deserialize(result.content)
            self.assertEqual(db.execute('SELECT name FROM students_student').fetchone(), ('Test Child',))
            self.assertEqual(db.execute('SELECT count(*) FROM accounts_backup').fetchone(), (0,))
        finally:
            db.close()
        self.assertEqual(Student.objects.get().name, 'Changed')

    def test_invalid_confirmation(self):
        self.create['new-admin_password'] = 'incorrect'
        self.client.post(self.url, self.create)
        self.assertFalse(Backup.objects.exists())
