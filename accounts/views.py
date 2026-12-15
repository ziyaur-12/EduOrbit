from accounts.activity import record
from django import forms
from .login_limit import clear_limit
from .models import Profile
from django.contrib.auth.forms import PasswordChangeForm
from django.contrib.auth.views import PasswordChangeView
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
        clear_limit(self.request.user.username)
        record(self.request.user, 'access', 'Password changed')
        Profile.objects.filter(user=self.request.user).update(must_change_password=False)
        messages.success(self.request, 'Password updated.')
        return response


class ProfileForm(UniqueEmailMixin, forms.ModelForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        profile = getattr(self.instance, 'profile', None)
        self.fields['email'].required = self.instance.is_superuser or (
            profile is not None and profile.role != 'student')

    class Meta:
        model = User
        fields = ('first_name', 'last_name', 'email')


def settings(request):
    form = ProfileForm(request.POST if request.method == 'POST' else None, instance=request.user)
    if form.is_valid():
        form.save()
        record(request.user, 'account', 'Profile saved')
        messages.success(request, 'Profile saved.')
        return redirect('settings')
    return render(request, 'accounts/settings.html', {'form': form})
