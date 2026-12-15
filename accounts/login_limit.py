from datetime import timedelta
from math import ceil

from accounts.activity import record
from django import forms
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.models import User
from django.db import transaction
from django.utils import timezone
from django.utils.crypto import salted_hmac

from .models import LoginLimit

LIMIT = 5
WINDOW = timedelta(minutes=15)


def login_key(username):
    return salted_hmac('eduorbit.login.limit', username, algorithm='sha256').hexdigest()


def clear_limit(username):
    LoginLimit.objects.filter(pk=login_key(username)).delete()


class LimitedAuthenticationForm(AuthenticationForm):
    retry_after = None

    def clean(self):
        username = self.cleaned_data.get('username')
        if not username or not self.cleaned_data.get('password'):
            return super().clean()

        # Serialize password checks across workers, including unknown usernames.
        with transaction.atomic():
            now = timezone.now()
            LoginLimit.objects.filter(expires__lte=now).delete()
            row, _ = LoginLimit.objects.select_for_update().get_or_create(
                key=login_key(username), defaults={'expires': now + WINDOW})
            if row.failures < LIMIT:
                try:
                    data = super().clean()
                except forms.ValidationError as exc:
                    row.failures += 1
                    if row.failures == LIMIT:
                        row.expires = timezone.now() + WINDOW
                        account = User.objects.filter(username=username).first()
                        if account:
                            record(account, 'access', 'Sign-in paused after failed attempts')
                    row.save()
                    error = exc
                else:
                    row.delete()
                    return data
            if row.failures >= LIMIT:
                self.retry_after = max(1, ceil((row.expires - timezone.now()).total_seconds()))
                error = forms.ValidationError(
                    'Too many sign-in attempts. Try again in %(minutes)d min or use Forgot password?',
                    params={'minutes': ceil(self.retry_after / 60)}, code='rate_limited')
        # Raising inside atomic would roll back the failed attempt.
        raise error
