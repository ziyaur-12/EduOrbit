import json
import os
import subprocess
import sys
import zlib
from collections import Counter

from cryptography.exceptions import InvalidTag
from django import forms
from django.conf import settings
from django.contrib import messages
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.cache import never_cache
from django.views.decorators.debug import sensitive_post_parameters, sensitive_variables
from django.views.decorators.http import require_GET, require_http_methods

from school_backup import MODELS, decrypt, encrypt, snapshot
from .activity import record
from .management_views import ConfirmAdmin
from .models import Backup

MAX_FILE = 5 * 1024 * 1024
MAX_DATA = 16 * 1024 * 1024


def password_field(label):
    return forms.CharField(label=label, min_length=16, strip=False,
                           widget=forms.PasswordInput(attrs={'autocomplete': 'new-password'}))


class CreateForm(ConfirmAdmin):
    passphrase = password_field('New backup passphrase (16+ characters)')
    confirm = password_field('Repeat backup passphrase')

    def clean(self):
        data = super().clean()
        if data.get('passphrase') != data.get('confirm'):
            self.add_error('confirm', 'Passphrases must match.')
        elif data.get('passphrase') and data.get('passphrase') == data.get('admin_password'):
            self.add_error('passphrase', 'Choose a separate backup passphrase.')
        return data


class OpenForm(ConfirmAdmin):
    saved = forms.ModelChoiceField(queryset=Backup.objects.none(), required=False,
                                   label='Saved backup', empty_label='Choose a file below instead')
    archive = forms.FileField(required=False, label='Or upload a .eduorbit file (max 5 MB)',
                              widget=forms.FileInput(attrs={'accept': '.eduorbit'}))
    passphrase = password_field('Backup passphrase')
    confirm_restore = forms.BooleanField(required=False, label='I understand the restored copy contains private, readable data.')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['saved'].queryset = Backup.objects.defer('archive')
        self.fields['saved'].label_from_instance = lambda obj: obj.filename

    def clean(self):
        data = super().clean()
        upload = data.get('archive')
        if bool(upload) == bool(data.get('saved')):
            raise forms.ValidationError('Choose one saved backup or upload one file.')
        if upload and (upload.size > MAX_FILE or not upload.name.lower().endswith('.eduorbit')):
            self.add_error('archive', 'Select a .eduorbit archive up to 5 MB.')
        return data


def owner(request):
    if not request.user.is_superuser:
        raise PermissionDenied


def attachment(data, filename):
    response = HttpResponse(data, content_type='application/octet-stream')
    response['Content-Disposition'] = f'attachment; filename="{filename}"'
    return response


@never_cache
@require_GET
def download(request, pk):
    owner(request)
    backup = get_object_or_404(Backup, pk=pk)
    record(request.user, 'export', 'Encrypted backup downloaded', backup.filename)
    return attachment(bytes(backup.archive), backup.filename)


def summarize(data):
    rows = json.loads(data)
    counts = Counter(row['model'] for row in rows)
    if not counts['accounts.school'] or set(counts).difference(MODELS):
        raise ValueError
    courses = {row['pk']: row['fields']['name'] for row in rows if row['model'] == 'courses.course'}
    students = []
    for row in rows:
        if row['model'] == 'students.student':
            fields = row['fields']
            students.append((fields['name'], fields['roll_number'], courses[fields['course']], fields['section']))
            if len(students) == 50:
                break
    return {'total': len(rows), 'students': students, 'student_count': counts['students.student'],
            'attendance': counts['attendance.attendance'], 'teachers': counts['teachers.teacher'],
            'accounts': counts['auth.user']}


@sensitive_variables()
def recover(data, target):
    result = subprocess.run(
        [sys.executable, str(settings.BASE_DIR / 'backup_worker.py'), target],
        input=data, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=24, check=True)
    if target == 'sqlite' and not result.stdout.startswith(b'SQLite format 3'):
        raise ValueError
    return result.stdout


@never_cache
@require_http_methods(['GET', 'POST'])
@sensitive_post_parameters()
@sensitive_variables()
def dashboard(request):
    owner(request)
    action = request.POST.get('action')
    postgres = bool(os.environ.get('BACKUP_RESTORE_URL'))
    create = CreateForm(request.POST if action == 'create' else None, actor=request.user, prefix='new')
    opening = action in ('preview', 'sqlite', 'postgres')
    form = OpenForm(request.POST if opening else None, request.FILES if opening else None,
                    actor=request.user, prefix='open')
    preview = None
    if create.is_valid():
        data = snapshot()
        if len(data) <= MAX_DATA:
            blob = encrypt(data, create.cleaned_data['passphrase'])
            if len(blob) <= MAX_FILE:
                with transaction.atomic():
                    backup = Backup.objects.create(creator=request.user.username, archive=blob,
                                                   size=len(blob), records=summarize(data)['total'])
                    record(request.user, 'export', 'Backup created', backup.filename)
                messages.success(request, 'Backup created. Download a separate copy from history.')
                return redirect('backups')
        create.add_error(None, 'Data exceeds the web backup limit. Use the offline tool.')
    if form.is_valid():
        values = form.cleaned_data
        if action == 'postgres' and not postgres:
            raise PermissionDenied
        if action != 'preview' and not values.get('confirm_restore'):
            form.add_error('confirm_restore', 'Confirm before restoring.')
        else:
            saved = values['saved']
            blob = bytes(saved.archive) if saved else values['archive'].read()
            try:
                data = decrypt(blob, values['passphrase'], limit=MAX_DATA)
                preview = summarize(data)
                if action == 'preview':
                    record(request.user, 'export', 'Backup previewed')
                else:
                    result = recover(data, action)
                    record(request.user, 'export', 'Backup restored to separate database', action)
                    if action == 'sqlite':
                        return attachment(result, 'eduorbit-review.sqlite3')
                    messages.success(request, 'Restored to the separate PostgreSQL destination.')
                    return redirect('backups')
            except (InvalidTag, ValueError, KeyError, TypeError, AttributeError, zlib.error, RecursionError):
                form.add_error(None, 'Check the backup passphrase and file. Invalid or oversized archive.')
            except (subprocess.SubprocessError, OSError):
                form.add_error(None, 'Restore failed. Check the destination is empty before retrying.')
    history = Backup.objects.defer('archive')
    return render(request, 'accounts/backups.html', {
        'create': create, 'open_form': form, 'preview': preview,
        'history': history, 'latest': history.first(), 'postgres': postgres,
    })
