from accounts.activity import record
from django.contrib import messages
from django.contrib.auth.decorators import permission_required
from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404, render, redirect
from django.db import transaction
from django.utils.timezone import localdate
from .forms import ClassDay, Filters, MarkForm
from .models import Attendance
from accounts.access import students_for


@permission_required('attendance.view_attendance', raise_exception=True)
def history(request):
    filters = Filters(request.GET, user=request.user)
    _, marks = filters.results()
    return render(request, 'attendance/history.html', {
        'filters': filters, 'marks': marks, 'back': 'attendance',
        'present': marks.filter(status='P').count(), 'absent': marks.filter(status='A').count(),
    })


@permission_required('attendance.view_attendance', raise_exception=True)
def mark(request, pk=None):
    action = 'change' if pk is not None else 'add'
    if not request.user.has_perm(f'attendance.{action}_attendance'):
        raise PermissionDenied
    instance = get_object_or_404(Attendance, student__in=students_for(request.user), pk=pk) if pk is not None else None
    form = MarkForm(request.POST if request.method == 'POST' else None, instance=instance, user=request.user)
    if form.is_valid():
        with transaction.atomic():
            mark = form.save()
            record(request.user, 'attendance', 'Mark updated' if pk else 'Mark added',
                   f'{mark.date} · Roll {mark.student.roll_number} · {mark.get_status_display()}')
        messages.success(request, 'Attendance saved.')
        return redirect('attendance')
    return render(request, 'record_form.html', {
        'kind': 'attendance', 'back': 'attendance', 'form': form, 'object': instance,
    })


@permission_required(('attendance.add_attendance', 'attendance.change_attendance'), raise_exception=True)
@transaction.atomic
def bulk(request):
    posting = request.method == 'POST'
    form = ClassDay(request.POST if posting else request.GET or None, user=request.user,
                    initial={'date': localdate()})
    context = {'form': form}
    if form.is_valid():
        course = form.cleaned_data['course']
        day = form.cleaned_data['date']
        roster = list(form.roster(request.user))
        existing = {mark.student_id: mark for mark in Attendance.objects.select_for_update().filter(
            date=day, student__in=roster)}
        rows = []
        for student in roster:
            previous = existing.get(student.pk)
            status = previous.status if previous else ''
            if posting:
                status = request.POST.get(f'status_{student.pk}')
            rows.append((student, status))
        context.update(rows=rows, course=course, day=day)
        if posting and rows:
            if any(value not in dict(Attendance.STATUS) for _, value in rows):
                form.add_error(None, 'Choose Present or Absent for every student.')
            else:
                for student, value in rows:
                    Attendance.objects.update_or_create(
                        student=student, date=day, defaults={'status': value})
                present = sum(value == 'P' for _, value in rows)
                record(request.user, 'attendance', 'Class attendance saved',
                       f'{day} · {course.name} · {present} present, {len(rows) - present} absent')
                messages.success(request, f'Attendance saved for {len(rows)} students in {course}.')
                return redirect('attendance')
    return render(request, 'attendance/bulk.html', context)
