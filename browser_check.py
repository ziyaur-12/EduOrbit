import os
import subprocess
from unittest.mock import patch

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
import django
from django.conf import settings

settings.DATABASES['default']['NAME'] = 'file:browsercheck?mode=memory&cache=shared'
django.setup()

from django.contrib.auth.models import User
from django.contrib.staticfiles.testing import StaticLiveServerTestCase
from django.test.runner import DiscoverRunner


class Browser(StaticLiveServerTestCase):
    @patch('accounts.login_otp.generate_code', return_value='012345')
    def test_portal(self, mock_code):
        User.objects.create_superuser('testadmin', email='owner@example.org', password='test-pass-123')
        subprocess.run(['node', 'browser_check.cjs', self.live_server_url], check=True)


if __name__ == '__main__':
    raise SystemExit(DiscoverRunner().run_tests(['browser_check.Browser']))
