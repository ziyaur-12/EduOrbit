import csv
from calendar import monthrange

from accounts.activity import record
from django.contrib.auth.decorators import permission_required
from django.http import HttpResponse
from django.shortcuts import render
from django.utils.timezone import localdate

from reports.views import safe_cell
from .forms import SheetFilter
from .models import Attendance


@permission_required('students.add_student', raise_exception=True)
def monthly(request):
    params = request.GET.copy()
    params.setdefault('month', localdate().strftime('%Y-%m'))
    form = SheetFilter(params, user=request.user)
    context = {'form': form}
    if form.is_valid():
        month = form.cleaned_data['month']
        days = range(1, monthrange(month.year, month.month)[1] + 1)
        roster = form.roster(request.user)
        marks = Attendance.objects.filter(student__in=roster, date__year=month.year,
                                          date__month=month.month).order_by()
        lookup = {(pk, day.day): status for pk, day, status in
                  marks.values_list('student_id', 'date', 'status')}
        rows = []
        for student in roster:
            cells = [lookup.get((student.pk, day), '') for day in days]
            rows.append((student, cells, cells.count('P'), cells.count('A')))
        if params.get('export') == 'csv':
            response = HttpResponse(content_type='text/csv; charset=utf-8')
            response['Content-Disposition'] = f'attachment; filename="attendance-{month:%Y-%m}.csv"'
            writer = csv.writer(response)
            writer.writerow(['Student', 'Roll number', 'Class', 'Section', *days, 'Present', 'Absent'])
            for student, cells, present, absent in rows:
                fields = [student.name, student.roll_number, student.course.name, student.section]
                writer.writerow([*map(safe_cell, fields), *cells, present, absent])
            record(request.user, 'export', 'Monthly sheet exported', f'{month:%Y-%m}')
            return response
        context.update(days=days, rows=rows, month=month)
    return render(request, 'attendance/sheet.html', context)
