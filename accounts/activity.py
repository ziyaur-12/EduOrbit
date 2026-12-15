from django import forms
from django.contrib.auth.signals import user_logged_in, user_logged_out
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db.models import Q
from django.dispatch import receiver
from django.shortcuts import render
from django.views.decorators.http import require_GET

from .access import role, school_id
from .models import Activity


def record(user, category, action, target=''):
    # Only pass explicit labels and identifiers here, never form or request data.
    if user and user.is_authenticated and school_id(user):
        Activity.objects.create(school_id=school_id(user), actor=user.username,
                                category=category, action=action, target=target[:255])


@receiver(user_logged_in)
def signed_in(sender, user, **kwargs):
    record(user, 'access', 'Signed in')


@receiver(user_logged_out)
def signed_out(sender, user, **kwargs):
    record(user, 'access', 'Signed out')


class ActivityFilter(forms.Form):
    q = forms.CharField(label='Username, action or record', required=False, max_length=150)
    category = forms.ChoiceField(required=False, choices=[('', 'All categories'), *Activity.Category.choices])
    day = forms.DateField(required=False, widget=forms.DateInput(attrs={'type': 'date'}))


@require_GET
def history(request):
    if role(request.user) != 'principal':
        raise PermissionDenied
    events = Activity.objects.filter(school_id=school_id(request.user))
    form = ActivityFilter(request.GET)
    if form.is_valid():
        data = form.cleaned_data
        if term := data['q']:
            events = events.filter(Q(actor__icontains=term) | Q(target__icontains=term) |
                                   Q(action__icontains=term))
        if data['category']:
            events = events.filter(category=data['category'])
        if data['day']:
            events = events.filter(created_at__date=data['day'])
    else:
        events = events.none()
    params = request.GET.copy()
    params.pop('page', None)
    return render(request, 'accounts/activity.html', {
        'form': form, 'params': params.urlencode(),
        'page': Paginator(events, 25).get_page(request.GET.get('page')),
    })
