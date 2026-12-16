"""Offline EduOrbit data backup and recovery. Run from the project root."""
import argparse
import getpass
import io
import os
import sys
import zlib
from collections import Counter
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

import django
import dj_database_url
from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.scrypt import Scrypt
from django.conf import settings
from django.core.management import call_command
from django.db import connections, transaction

HEADER = b'EduOrbit-v1'
MODELS = ('auth.group', 'auth.user', 'accounts.school', 'courses.course',
          'students.student', 'teachers.teacher', 'accounts.profile',
          'attendance.attendance', 'accounts.activity')


@contextmanager
def redirect_stdin(stream):
    original = sys.stdin
    try:
        sys.stdin = stream
        yield
    finally:
        sys.stdin = original


def cipher(password, salt):
    key = Scrypt(salt=salt, length=32, n=2**16, r=8, p=1).derive(password.encode())
    return AESGCM(key)


def encrypt(data, password):
    salt, nonce = os.urandom(16), os.urandom(12)
    return HEADER + salt + nonce + cipher(password, salt).encrypt(nonce, zlib.compress(data), HEADER)


def decrypt(blob, password, *, limit=None):
    if not blob.startswith(HEADER) or len(blob) < len(HEADER) + 44:
        raise ValueError('Invalid backup')
    payload = blob[len(HEADER):]
    compressed = cipher(password, payload[:16]).decrypt(payload[16:28], payload[28:], HEADER)
    if limit is None:
        return zlib.decompress(compressed)
    stream = zlib.decompressobj()
    data = stream.decompress(compressed, limit + 1)
    if len(data) > limit or not stream.eof or stream.unused_data:
        raise ValueError('Invalid or oversized archive')
    return data


def snapshot():
    output = io.StringIO()
    with transaction.atomic():
        db = connections['default']
        if db.vendor == 'postgresql':
            with db.cursor() as cursor:
                cursor.execute('SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY')
        call_command('dumpdata', *MODELS, use_natural_foreign_keys=True,
                     stdout=output, verbosity=0)
    return output.getvalue().encode()


def restore(data, alias):
    import json
    from django.apps import apps
    db = connections[alias]
    if db.introspection.table_names(include_views=True):
        raise ValueError('Target already contains tables')
    expected = Counter(item['model'] for item in json.loads(data))
    if not expected['accounts.school'] or set(expected).difference(MODELS):
        raise ValueError('Unexpected models')
    call_command('migrate', database=alias, interactive=False, verbosity=0)
    with transaction.atomic(using=alias):
        with redirect_stdin(io.StringIO(data.decode())):
            call_command('loaddata', '-', format='json', database=alias, verbosity=0)
        db.check_constraints()
        for label in MODELS:
            if apps.get_model(label).objects.using(alias).count() != expected[label]:
                raise ValueError('Record count mismatch')
    return sum(expected.values())


def postgres():
    return postgres_config(getpass.getpass('Supabase session pooler URL (hidden): ').strip())


def postgres_config(url):
    if not url.startswith(('postgresql://', 'postgres://')):
        raise ValueError('Invalid URL')
    config = dj_database_url.parse(url)
    if not config.get('HOST') or not config.get('PASSWORD'):
        raise ValueError('Incomplete URL')
    config['OPTIONS'] = {'sslmode': 'require'}
    return config


def run():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['backup', 'verify', 'restore'])
    parser.add_argument('archive', type=Path, nargs='?')
    target = parser.add_mutually_exclusive_group()
    target.add_argument('--supabase', action='store_true')
    target.add_argument('--sqlite', type=Path)
    args = parser.parse_args()
    if (args.action == 'backup') != (args.archive is None):
        parser.error('Supply a backup file only for verify and restore.')
    if args.action == 'restore' and not (args.supabase or args.sqlite):
        parser.error('Choose a new --sqlite file or an empty --supabase project.')
    if args.action == 'verify' and (args.supabase or args.sqlite):
        parser.error('Verification uses an isolated in-memory database.')
    if os.getenv('RENDER'):
        parser.error('Run offline from a trusted computer.')
    os.environ['DJANGO_SETTINGS_MODULE'] = 'config.settings'
    memory = {'ENGINE': 'django.db.backends.sqlite3', 'NAME': ':memory:'}
    if args.action == 'backup':
        source = args.sqlite or settings.BASE_DIR / 'db.sqlite3'
        if not args.supabase and not source.is_file():
            parser.error('Local source database does not exist.')
        settings.DATABASES['default'] = postgres() if args.supabase else dict(memory, NAME=source)
    else:
        settings.DATABASES['default'] = memory.copy()
    settings.DATABASES['check_copy'] = memory.copy()
    settings.DATABASES['destination'] = memory.copy()
    django.setup()
    password = getpass.getpass('Backup passphrase (hidden): ')
    if args.action == 'backup':
        if len(password) < 16 or password != getpass.getpass('Confirm passphrase: '):
            parser.error('Use at least 16 characters and enter the same passphrase twice.')
        data = snapshot()
        connections['default'].close()
        blob = encrypt(data, password)
    else:
        blob = args.archive.read_bytes()
    data = decrypt(blob, password)
    total = restore(data, 'check_copy')
    print(f'In-memory restore passed ({total} records).')
    if args.action == 'backup':
        folder = Path('backups')
        folder.mkdir(mode=0o700, exist_ok=True)
        source_name = 'supabase' if args.supabase else 'local'
        stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
        path = folder / f'{source_name}-{stamp}.eduorbit'
        with path.open('xb') as f:
            f.write(blob)
        print(f'Encrypted backup saved to {path}')
    if args.action == 'restore':
        if args.supabase:
            print('Use a NEW empty destination. Never enter the current production URL here.')
            config = postgres()
        else:
            args.sqlite.touch(exist_ok=False)
            config = dict(memory, NAME=args.sqlite)
        connections.databases['destination'].update(config)
        restore(data, 'destination')
        print('Restore completed. Check accounts and attendance before switching databases.')


if __name__ == '__main__':
    try:
        run()
    except InvalidTag:
        sys.exit('Wrong passphrase or damaged backup.')
    except ValueError as exc:
        if str(exc) == 'Target already contains tables':
            sys.exit('Restore stopped. Choose an empty database.')
        sys.exit('Invalid backup or connection details.')
    except FileExistsError:
        sys.exit('Destination file exists. Choose a new path.')
    except Exception as exc:
        # Driver and fixture errors can contain private student data or credentials.
        sys.exit(f'Backup operation stopped ({type(exc).__name__}). Check the source, migrations and empty destination.')
