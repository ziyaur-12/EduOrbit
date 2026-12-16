"""Restore in a separate process so loaddata never swaps the web server's stdin."""
import os
import sys

import django
from django.conf import settings
from django.db import connections

from school_backup import postgres_config, restore


def main():
    os.environ.pop('RENDER', None)
    os.environ['DJANGO_SETTINGS_MODULE'] = 'config.settings'
    target = sys.argv[1]
    if target not in ('sqlite', 'postgres'):
        raise ValueError('Unknown destination')
    db = {'ENGINE': 'django.db.backends.sqlite3', 'NAME': ':memory:'}
    if target == 'postgres':
        db = postgres_config(os.environ['BACKUP_RESTORE_URL'])
    settings.DATABASES = {'default': db}
    django.setup()
    data = sys.stdin.buffer.read()
    restore(data, 'default')
    if target == 'sqlite':
        sys.stdout.buffer.write(connections['default'].connection.serialize())


if __name__ == '__main__':
    main()
