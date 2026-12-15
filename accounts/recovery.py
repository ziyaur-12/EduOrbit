import logging
import secrets
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta

from accounts.activity import record
from django import forms
from django.conf import settings
from django.contrib.auth.decorators import login_not_required
from django.contrib.auth.forms import PasswordResetForm, SetPasswordForm
from django.contrib.auth.models import User
from django.contrib.auth.tokens import default_token_generator
from django.core.mail import get_connection, send_mail
from django.db import transaction
from django.shortcuts import redirect, render
from django.utils import timezone
from django.utils.crypto import salted_hmac
from django.views.decorators.cache import never_cache
from django.views.decorators.debug import sensitive_post_parameters

from .login_limit import clear_limit
from .models import Profile, Recovery

logger = logging.getLogger(__name__)
mailer = ThreadPoolExecutor(max_workers=3)


class CodeForm(forms.Form):
    code = forms.RegexField(
        r'^[0-9]{6}$', label='6-digit code',
        widget=forms.TextInput(attrs={'inputmode': 'numeric', 'autocomplete': 'one-time-code',
                                      'maxlength': 6}),
        error_messages={'invalid': 'Enter all six digits.'})


def digest(challenge, code):
    return salted_hmac('eduorbit.recovery', challenge + code, algorithm='sha256').hexdigest()


def deliver(subject, body, email):
    try:
        if not send_mail(subject, body, None, [email]):
            raise OSError('Mail not accepted')
    except (OSError, ValueError, KeyError) as error:
        # Never log the address, message, OTP or provider credentials.
        logger.error('Recovery delivery failed (%s, status %s)',
                     type(error).__name__, getattr(error, 'code', 'unknown'))


@transaction.atomic
def issue(user, challenge, username_only):
    now = timezone.now()
    user = User.objects.select_for_update().filter(pk=user.pk, email=user.email, is_active=True).first()
    if not user or not user.has_usable_password():
        return None
    recovery, _ = Recovery.objects.select_for_update().get_or_create(
        user=user, defaults={'window_start': now})
    if recovery.window_start <= now - timedelta(hours=1):
        recovery.window_start, recovery.sent = now, 0
    last = recovery.last_username if username_only else recovery.last_sent
    if recovery.sent >= 5 or (last and last > now - timedelta(minutes=1)):
        return None

    recovery.sent += 1
    body = f'Your EduOrbit username is {user.username}.'
    subject = 'Your EduOrbit username'
    token = None
    if username_only:
        recovery.last_username = now
    else:
        recovery.last_sent = now
        code = f'{secrets.randbelow(1000000):06d}'
        recovery.challenge = challenge
        recovery.digest = digest(challenge, code)
        recovery.attempts = 0
        recovery.expires = now + timedelta(seconds=settings.PASSWORD_RESET_TIMEOUT)
        token = default_token_generator.make_token(user)
        subject = 'Your EduOrbit password reset code'
        body += f'\n\nReset code: {code}\nThis code expires in 10 minutes. Never share it.'
    recovery.save()
    body += '\n\nIf you did not request this email, you can ignore it.'
    # Keep provider latency out of the public response.
    transaction.on_commit(lambda: mailer.submit(deliver, subject, body, user.email))
    return token


@login_not_required
@never_cache
def request_email(request, username_only=False):
    form = PasswordResetForm(request.POST if request.method == 'POST' else None)
    if form.is_valid():
        try:
            with get_connection():
                pass
        except (OSError, ValueError, KeyError):
            form.add_error(None, 'Email service unavailable. Contact your school administrator.')
        else:
            users = list(form.get_users(form.cleaned_data['email']))
            challenge = secrets.token_hex(32)
            token = issue(users[0], challenge, username_only) if len(users) == 1 else None
            if username_only:
                return render(request, 'accounts/reset.html', {'sent': True})
            if token or 'recovery' not in request.session:
                request.session['recovery'] = [challenge, token or secrets.token_hex(32)]
            return redirect('password_reset_done')
    return render(request, 'accounts/reset.html', {'form': form, 'username_only': username_only})


def pending(request, verified=False):
    challenge, token = request.session.get('verified' if verified else 'recovery', ('', ''))
    if not challenge:
        return None
    row = Recovery.objects.select_for_update().select_related('user').filter(
        challenge=challenge, expires__gt=timezone.now(), attempts__lt=5, user__is_active=True).first()
    if (row and bool(row.digest) != verified and row.user.has_usable_password()
            and default_token_generator.check_token(row.user, token)):
        return row


@login_not_required
@never_cache
@sensitive_post_parameters('code')
@transaction.atomic
def verify(request):
    form = CodeForm(request.POST if request.method == 'POST' else None)
    if form.is_valid():
        row = pending(request)
        if row and secrets.compare_digest(row.digest, digest(row.challenge, form.cleaned_data['code'])):
            row.digest = ''
            row.save(update_fields=['digest'])
            request.session.cycle_key()
            request.session['verified'] = request.session.pop('recovery')
            return redirect('password_reset_confirm')
        if row:
            row.attempts += 1
            row.save(update_fields=['attempts'])
        form.add_error('code', 'Invalid or expired code. Try again or request a new code.')
    return render(request, 'accounts/reset_sent.html', {'form': form})


@login_not_required
@never_cache
@sensitive_post_parameters()
@transaction.atomic
def new_password(request):
    row = pending(request, verified=True)
    if not row:
        return redirect('password_reset')
    form = SetPasswordForm(row.user, request.POST if request.method == 'POST' else None)
    if form.is_valid():
        if row.user.check_password(form.cleaned_data['new_password1']):
            form.add_error('new_password1', 'Choose a different password.')
        else:
            form.save()
            clear_limit(row.user.username)
            record(row.user, 'access', 'Password reset by email')
            Profile.objects.filter(user=row.user).update(must_change_password=False)
            row.challenge = ''
            row.save(update_fields=['challenge'])
            request.session.pop('verified', None)
            return redirect('password_reset_complete')
    return render(request, 'accounts/reset_confirm.html', {'form': form})
