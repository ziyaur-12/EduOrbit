from smtplib import SMTPException

from django import forms
from django.conf import settings as django_settings
from .mail import MissingSender
from .models import Profile
from django.contrib.auth.forms import PasswordResetForm, PasswordChangeForm
from django.template.loader import render_to_string
from django.contrib.auth.views import PasswordResetView, PasswordChangeView
from django.core.mail import EmailMessage, get_connection
from django.contrib import messages
from django.contrib.auth.models import User
from django.shortcuts import render, redirect


class UniqueEmailMixin:
    def clean_email(self):
        email = self.cleaned_data['email']
        if email and User.objects.exclude(pk=self.instance.pk).filter(email__iexact=email).exists():
            raise forms.ValidationError('This email is already registered.')
        return email


class NewPasswordForm(PasswordChangeForm):
    def clean_new_password1(self):
        password = self.cleaned_data['new_password1']
        if self.user.check_password(password):
            raise forms.ValidationError('Choose a different password.')
        return password


class FirstPasswordChange(PasswordChangeView):
    form_class = NewPasswordForm

    def form_valid(self, form):
        response = super().form_valid(form)
        Profile.objects.filter(user=self.request.user).update(must_change_password=False)
        messages.success(self.request, 'Password updated.')
        return response


class ProfileForm(UniqueEmailMixin, forms.ModelForm):
    class Meta:
        model = User
        fields = ('first_name', 'last_name', 'email')


def settings(request):
    form = ProfileForm(request.POST if request.method == 'POST' else None, instance=request.user)
    if form.is_valid():
        form.save()
        messages.success(request, 'Profile saved.')
        return redirect('settings')
    return render(request, 'accounts/settings.html', {'form': form})


class EmailResetForm(PasswordResetForm):
    def send_mail(self, subject_template_name, email_template_name, context,
                  from_email, to_email, html_email_template_name=None):
        subject = "".join(render_to_string(subject_template_name, context).splitlines())
        body = render_to_string(email_template_name, context)
        message = EmailMessage(subject, body, from_email, [to_email], connection=self.sender)
        if not message.send():
            raise OSError("Reset message not accepted")


class EmailResetView(PasswordResetView):
    form_class = EmailResetForm

    def form_valid(self, form):
        # Connect before looking up the recipient, including unknown addresses.
        try:
            with get_connection() as sender:
                form.sender = sender
                return super().form_valid(form)
        except MissingSender:
            if django_settings.DEBUG and self.request.META.get('REMOTE_ADDR') in ('127.0.0.1', '::1'):
                form.add_error(None, r"Sender email isn't configured. In the project terminal, run .venv\Scripts\python manage.py setup_gmail once, then try again.")
            else:
                form.add_error(None, "Email service unavailable. Contact the portal administrator.")
            return self.form_invalid(form)
        except (SMTPException, OSError, ValueError, KeyError):
            form.add_error(None, "Email service unavailable. Contact the portal administrator.")
            return self.form_invalid(form)
