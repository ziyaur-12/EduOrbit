import logging
import secrets
from datetime import timedelta

from django.contrib.auth import login
from django.contrib.auth.decorators import login_not_required
from django.contrib.auth.models import User
from django.contrib.auth.views import LoginView
from django.core.mail import send_mail
from django.core.validators import validate_email
from django.core.exceptions import ValidationError
from django.db import transaction
from django.shortcuts import redirect, render
from django.utils import timezone
from django.utils.crypto import salted_hmac
from django.views.decorators.cache import never_cache
from django.views.decorators.debug import sensitive_post_parameters

from .access import role
from .login_limit import LimitedAuthenticationForm
from .models import LoginChallenge
from .recovery import CodeForm

logger = logging.getLogger(__name__)
LIFETIME = timedelta(minutes=5)
PENDING = 'pending_admin_login'


def proof(user, nonce):
    # Bind the password step to this account state and browser session.
    value = repr((user.pk, user.password, user.email, user.is_superuser, role(user), nonce))
    return salted_hmac('eduorbit.login.proof', value, algorithm='sha256').hexdigest()


def code_hash(nonce, code):
    return salted_hmac('eduorbit.login.code', nonce + code, algorithm='sha256').hexdigest()


def generate_code():
    return f'{secrets.randbelow(1000000):06d}'


def send_code(request, user):
    try:
        validate_email(user.email)
    except ValidationError:
        return 'A valid email is required. Contact the school owner.'
    if User.objects.filter(email__iexact=user.email).exclude(pk=user.pk).exists():
        return 'A unique email is required. Contact the school owner.'
    now = timezone.now()
    nonce = secrets.token_hex(32)
    with transaction.atomic():
        row, _ = LoginChallenge.objects.select_for_update().get_or_create(
            user=user, defaults={'sent_at': now, 'window_start': now})
        if row.digest and row.sent_at > now - timedelta(minutes=1):
            return 'Please wait one minute before requesting another code.'
        if row.window_start <= now - timedelta(hours=1):
            row.window_start, row.sent = now, 0
        if row.sent >= 10:
            return 'Code request limit reached. Try again in an hour.'
        code = generate_code()
        row.nonce = nonce
        row.digest = code_hash(nonce, code)
        row.sent_at = now
        row.sent += 1
        row.attempts = 0
        row.save()
    try:
        if not send_mail('EduOrbit administrator sign-in',
                         f'Your sign-in code is {code}. It expires in 5 minutes. Never share it.',
                         None, [user.email]):
            raise OSError('Message rejected')
    except (OSError, ValueError, KeyError) as error:
        logger.error('Login email failed (%s)', type(error).__name__)
        LoginChallenge.objects.filter(user=user, nonce=nonce).update(digest='')
        return 'Could not send the code. Sign in again or contact the school owner.'
    request.session.cycle_key()
    request.session[PENDING] = [user.pk, proof(user, nonce)]
    return None


class PortalLogin(LoginView):
    template_name = 'accounts/login.html'
    redirect_field_name = None
    redirect_authenticated_user = True

    authentication_form = LimitedAuthenticationForm

    def form_invalid(self, form):
        response = super().form_invalid(form)
        if form.retry_after:
            response.status_code = 429
            response['Retry-After'] = str(form.retry_after)
        return response

    def form_valid(self, form):
        user = form.get_user()
        if role(user) != 'principal':
            self.request.session.pop(PENDING, None)
            return super().form_valid(form)
        error = send_code(self.request, user)
        if error:
            form.add_error(None, error)
            return self.form_invalid(form)
        return redirect('login_code')


@transaction.atomic
def check_code(request, code):
    user_id, signature = request.session[PENDING]
    row = LoginChallenge.objects.select_for_update().select_related('user').filter(
        user_id=user_id, user__is_active=True, attempts__lt=5,
        sent_at__gt=timezone.now() - LIFETIME).first()
    if not row or not row.digest or not secrets.compare_digest(signature, proof(row.user, row.nonce)):
        return False
    if not secrets.compare_digest(row.digest, code_hash(row.nonce, code)):
        row.attempts += 1
        row.save(update_fields=['attempts'])
        return False
    row.digest = ''
    row.save(update_fields=['digest'])
    request.session.pop(PENDING)
    login(request, row.user)
    request.session['verified_admin'] = row.user_id
    return True


@login_not_required
@never_cache
@sensitive_post_parameters('code')
def login_code(request):
    if request.user.is_authenticated or PENDING not in request.session:
        return redirect('login')
    if request.method == 'POST' and 'resend' in request.POST:
        user_id, signature = request.session[PENDING]
        row = LoginChallenge.objects.select_related('user').filter(
            user_id=user_id, user__is_active=True, sent_at__gt=timezone.now() - LIFETIME).first()
        if not row or not row.digest or not secrets.compare_digest(signature, proof(row.user, row.nonce)):
            return redirect('login')
        error = send_code(request, row.user)
        if not error:
            return redirect('login_code')
        return render(request, 'accounts/login_code.html', {'form': CodeForm(), 'error': error})
    else:
        form = CodeForm(request.POST if request.method == 'POST' else None)
        if form.is_valid():
            if check_code(request, form.cleaned_data['code']):
                return redirect('home')
            form.add_error('code', 'Invalid or expired code. After five attempts, sign in again.')
    return render(request, 'accounts/login_code.html', {'form': form})
