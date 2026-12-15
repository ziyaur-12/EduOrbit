"""Run with python backup_checks.py after installing requirements-backup.txt."""
import os
from pathlib import Path
import secrets
import sqlite3
import subprocess
import sys
import tempfile
import unittest


class BackupRoundTrip(unittest.TestCase):
    def test_encrypted_restore(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            source = root / 'source.sqlite3'
            restored = root / 'restored.sqlite3'
            password = secrets.token_urlsafe(24)

            def command(*args, secret=password, ok=True):
                env = dict(os.environ, PYTHONPATH=str(Path(__file__).resolve().parent))
                result = subprocess.run([sys.executable, '-c', """
import runpy, sys
from unittest.mock import patch
with patch('getpass.getpass', return_value=sys.stdin.readline().strip()):
    runpy.run_module('school_backup', run_name='__main__')
""", *args], cwd=root, env=env, text=True, input=secret, capture_output=True)
                self.assertEqual(result.returncode == 0, ok, result.stderr)

            subprocess.run([sys.executable, '-c', """
import sys, django, os
os.environ['DJANGO_SETTINGS_MODULE']='config.settings'
from django.conf import settings
settings.DATABASES['default'] = {'ENGINE':'django.db.backends.sqlite3','NAME':sys.argv[1]}
django.setup()
from django.core.management import call_command
call_command('migrate', verbosity=0)
from django.contrib.auth.models import User
from accounts.models import Profile
from courses.models import Course
from students.models import Student
from attendance.models import Attendance
parent = User.objects.create_user('example-parent')
profile = Profile.objects.create(user=parent, role='parent')
child = Student.objects.create(name='ExampleChild', roll_number='T1', course=Course.objects.create(name='Math'))
profile.children.add(child)
Attendance.objects.create(student=child, status='P', date='2026-12-01')
""", str(source)], check=True)
            command('backup', '--sqlite', str(source))
            archive = next((root / 'backups').glob('*.eduorbit'))
            blob = archive.read_bytes()
            self.assertNotIn(b'ExampleChild', blob)
            command('verify', str(archive), secret='wrong', ok=False)
            command('restore', str(archive), '--sqlite', str(restored))
            command('restore', str(archive), '--sqlite', str(restored), ok=False)
            with sqlite3.connect(restored) as db:
                self.assertEqual(db.execute('SELECT count(*) FROM accounts_profile_children').fetchone(), (1,))
                self.assertEqual(db.execute('SELECT status FROM attendance_attendance').fetchone(), ('P',))
            db.close()
            archive.write_bytes(blob[:-1] + bytes([blob[-1] ^ 1]))
            command('verify', str(archive), ok=False)


if __name__ == '__main__':
    unittest.main()
