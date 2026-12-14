from calendar import Calendar
from datetime import date

from django.shortcuts import get_object_or_404, render
from django.utils.timezone import localdate

from attendance.models import Attendance
from .access import students_for, role


def learner_dashboard(request):
    students = students_for(request.user).order_by('name')
    parent = role(request.user) == 'parent'
    selected = request.GET.get('child')
    if parent and selected:
        student = get_object_or_404(students, pk=selected) if selected.isdecimal() and len(selected) < 19 else None
    else:
        student = students.first()
    context = {'student': student, 'parent': parent, 'children': students}
    if student:
        try:
            month = date.fromisoformat(request.GET.get('month', '') + '-01')
        except ValueError:
            month = localdate().replace(day=1)
        marks = Attendance.objects.filter(student=student, date__year=month.year, date__month=month.month)
        days = {mark.date.day: mark.status for mark in marks}
        present = list(days.values()).count('P')
        weeks = [[(day, days.get(day)) for day in week]
                 for week in Calendar().monthdayscalendar(month.year, month.month)]
        context.update(month=month, weeks=weeks, present=present, absent=len(days)-present,
                       total=len(days), percentage=round(100*present/len(days), 1) if days else None)
    return render(request, 'accounts/learner.html', context)
