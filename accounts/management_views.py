from django import forms
from django.contrib import messages
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from teachers.models import Teacher
from .access import courses_for, role, school_id, students_for
from .models import Profile
from .views import UniqueEmailMixin


class AccountForm(UniqueEmailMixin, UserCreationForm):
    class Meta(UserCreationForm.Meta):
        fields = ('username', 'email')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['email'].label = 'Recovery email (optional)'
        self.fields['password1'].label = 'Temporary password'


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


def managed(user):
    if role(user) != 'principal':
        raise PermissionDenied
    return Profile.objects.select_related('user', 'teacher', 'student').filter(
        school_id=school_id(user), user__is_staff=False, user__is_superuser=False,
        role__in=('teacher', 'student', 'parent'))


def directory(request):
    return render(request, 'accounts/directory.html', {
        'profiles': managed(request.user).prefetch_related('classes', 'children').order_by('role', 'user__username'),
    })


@transaction.atomic
def provision(request, kind=None, pk=None):
    profiles = managed(request.user)
    data = request.POST if request.method == 'POST' else None
    if pk is not None:
        profile = get_object_or_404(profiles, pk=pk)
        account = None
    else:
        if kind not in ('student', 'teacher', 'parent'):
            raise PermissionDenied
        profile = Profile(role=kind, school_id=school_id(request.user))
        account = AccountForm(data)
    links = Links(data, instance=profile, admin=request.user)
    if data is not None and links.is_valid() and (account is None or account.is_valid()):
        if account is not None:
            profile.user = account.save()
        links.save()
        messages.success(request, 'Account saved.')
        return redirect('directory')
    return render(request, 'accounts/signup.html', {
        'account': account, 'links': links, 'profile': profile,
    })


@require_POST
def toggle(request, pk):
    profile = get_object_or_404(managed(request.user), pk=pk)
    profile.user.is_active = not profile.user.is_active
    profile.user.save(update_fields=['is_active'])
    messages.success(request, 'Account status updated.')
    return redirect('directory')
