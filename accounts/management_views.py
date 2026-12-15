import secrets

from accounts.activity import record
from django import forms
from django.contrib import messages
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.db.models import Q
from django.views.decorators.cache import never_cache
from django.views.decorators.debug import sensitive_post_parameters
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from teachers.models import Teacher
from .access import courses_for, role, school_id, students_for
from .login_limit import clear_limit
from .models import Profile
from .views import UniqueEmailMixin


class AccountForm(UniqueEmailMixin, UserCreationForm):
    class Meta(UserCreationForm.Meta):
        fields = ('username', 'email')

    def __init__(self, *args, kind, **kwargs):
        super().__init__(*args, **kwargs)
        configure_email(self, kind)
        self.fields['password1'].label = 'Temporary password'


class PrincipalForm(AccountForm):
    first_name = forms.CharField(label='Full name', max_length=150)

    class Meta(AccountForm.Meta):
        fields = ('first_name', 'username', 'email')


def configure_email(form, kind):
    field = form.fields['email']
    field.required = kind != 'student'
    field.label = 'Recovery email' if field.required else 'Recovery email (optional)'


class ConfirmAdmin(forms.Form):
    admin_password = forms.CharField(
        label='Your administrator password', strip=False,
        widget=forms.PasswordInput(attrs={'autocomplete': 'current-password'}))

    def __init__(self, *args, actor, **kwargs):
        self.actor = actor
        super().__init__(*args, **kwargs)

    def clean_admin_password(self):
        if not self.actor.check_password(self.cleaned_data['admin_password']):
            raise forms.ValidationError('Check your administrator password.')
        return self.cleaned_data['admin_password']


class EmailForm(UniqueEmailMixin, forms.ModelForm):
    class Meta:
        model = User
        fields = ('email',)


class Links(forms.ModelForm):
    class Meta:
        model = Profile
        fields = ('student', 'children', 'teacher', 'classes')
        widgets = {'classes': forms.CheckboxSelectMultiple, 'children': forms.CheckboxSelectMultiple}

    def __init__(self, *args, admin, **kwargs):
        super().__init__(*args, **kwargs)
        allowed = {'teacher': ('teacher', 'classes'), 'parent': ('children',), 'student': ('student',)}
        for field in list(self.fields):
            if field not in allowed[self.instance.role]:
                del self.fields[field]
                continue
            item = self.fields[field]
            item.required = True
            if field == 'classes':
                item.queryset = courses_for(admin)
            elif field == 'teacher':
                item.queryset = Teacher.objects.filter(school_id=school_id(admin))
                item.label_from_instance = lambda t: f'{t.name} · {t.email}'
            else:
                item.queryset = students_for(admin).order_by('name')
                item.label_from_instance = lambda s: f'{s.name} · {s.roll_number} · {s.course}'
            if field in ('student', 'teacher'):
                item.queryset = item.queryset.exclude(
                    profile__in=Profile.objects.exclude(pk=self.instance.pk))


def allowed_roles(user):
    roles = ('teacher', 'student', 'parent')
    return roles + ('principal',) if user.is_superuser else roles


def managed(user):
    if role(user) != 'principal':
        raise PermissionDenied
    return Profile.objects.select_related('user', 'teacher', 'student').filter(
        school_id=school_id(user), user__is_staff=False, user__is_superuser=False,
        role__in=allowed_roles(user))


def directory(request):
    profiles = managed(request.user)
    query = request.GET.get('q', '').strip()[:150]
    if query:
        profiles = profiles.filter(
            Q(user__username__icontains=query) | Q(user__first_name__icontains=query) |
            Q(student__roll_number__icontains=query) | Q(student__name__icontains=query) |
            Q(teacher__name__icontains=query) | Q(children__roll_number__icontains=query)
        ).distinct()
    return render(request, 'accounts/directory.html', {
        'query': query,
        'profiles': profiles.prefetch_related('classes', 'children').order_by('role', 'user__username'),
    })


@sensitive_post_parameters()
@transaction.atomic
def provision(request, kind=None, pk=None):
    profiles = managed(request.user)
    data = request.POST if request.method == 'POST' else None
    if pk is not None:
        profile = get_object_or_404(profiles.exclude(role='principal'), pk=pk)
        account = None
    else:
        if kind not in allowed_roles(request.user):
            raise PermissionDenied
        profile = Profile(role=kind, school_id=school_id(request.user))
        form_class = PrincipalForm if kind == 'principal' else AccountForm
        account = form_class(data, kind=kind)
    confirmation = None
    if kind == 'principal':
        links = None
        confirmation = ConfirmAdmin(data, actor=request.user)
    else:
        links = Links(data, instance=profile, admin=request.user)
    if data is not None and all(f.is_valid() for f in (links, account, confirmation) if f is not None):
        if account is not None:
            profile.user = account.save()
        if links is None:
            profile.save()
        else:
            links.save()
        record(request.user, 'account', 'Account created' if account else 'Assignments updated',
               f'{profile.role} · {profile.user.username}')
        messages.success(request, 'Account saved.')
        return redirect('directory')
    return render(request, 'accounts/signup.html', {
        'confirmation': confirmation, 'account': account, 'links': links, 'profile': profile,
    })


@require_POST
@transaction.atomic
def toggle(request, pk):
    profile = get_object_or_404(managed(request.user), pk=pk)
    profile.user.is_active = not profile.user.is_active
    profile.user.save(update_fields=['is_active'])
    record(request.user, 'account', 'Activated' if profile.user.is_active else 'Deactivated',
           profile.user.username)
    messages.success(request, 'Account status updated.')
    return redirect('directory')


@sensitive_post_parameters()
@never_cache
@transaction.atomic
def credentials(request, pk, action):
    profile = get_object_or_404(managed(request.user).select_for_update(of=('self', 'user')), pk=pk)
    data = request.POST if request.method == 'POST' else None
    confirmation = ConfirmAdmin(data, actor=request.user)
    email = None
    if action == 'email':
        email = EmailForm(data, instance=profile.user)
        configure_email(email, profile.role)
    if confirmation.is_valid() and (email is None or email.is_valid()):
        if email is not None:
            email.save()
            record(request.user, 'account', 'Recovery email saved', profile.user.username)
            messages.success(request, 'Recovery email saved.')
            return redirect('directory')
        temporary = secrets.token_urlsafe(15)
        profile.user.set_password(temporary)
        profile.user.save(update_fields=['password'])
        clear_limit(profile.user.username)
        record(request.user, 'account', 'Temporary password issued', profile.user.username)
        profile.must_change_password = True
        profile.save(update_fields=['must_change_password'])
        return render(request, 'accounts/credentials.html', {'profile': profile, 'temporary': temporary})
    return render(request, 'accounts/credentials.html', {
        'profile': profile, 'confirmation': confirmation, 'email': email,
    })
