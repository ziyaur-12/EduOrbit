import os
import subprocess

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
import django
from django.conf import settings

settings.DATABASES['default']['NAME'] = 'file:browsercheck?mode=memory&cache=shared'
django.setup()

from django.contrib.auth.models import User
from django.contrib.staticfiles.testing import StaticLiveServerTestCase
from django.test.runner import DiscoverRunner


class Browser(StaticLiveServerTestCase):
    def test_portal(self):
        User.objects.create_superuser('testadmin', password='test-pass-123')
        subprocess.run(['node', 'browser_check.cjs', self.live_server_url], check=True)


if __name__ == '__main__':
    raise SystemExit(DiscoverRunner().run_tests(['browser_check.Browser']))
