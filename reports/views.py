import csv

from accounts.activity import record
from django.contrib.auth.decorators import permission_required
from django.db.models import Count, Q
from django.http import HttpResponse
from django.shortcuts import render
from attendance.forms import Filters


def safe_cell(value):
    return "'" + value if value.lstrip().startswith(('=', '+', '-', '@')) else value


@permission_required('attendance.view_attendance', raise_exception=True)
def report(request):
    filters = Filters(request.GET, user=request.user)
    students, marks = filters.results()
    courses = students.values('course__name').annotate(total=Count('pk')).order_by('course__name')
    rows = students.annotate(
        present=Count('attendance', filter=Q(attendance__in=marks, attendance__status='P')),
        absent=Count('attendance', filter=Q(attendance__in=marks, attendance__status='A')),
    )
    if request.GET.get('export') == 'csv' and filters.is_valid():
        response = HttpResponse(content_type='text/csv; charset=utf-8')
        response['Content-Disposition'] = 'attachment; filename="attendance.csv"'
        writer = csv.writer(response)
        writer.writerow(['Roll number', 'Student', 'Course', 'Present', 'Absent'])
        for row in rows:
            writer.writerow([safe_cell(row.roll_number), safe_cell(row.name),
                             safe_cell(row.course.name), row.present, row.absent])
        record(request.user, 'export', 'Attendance report exported')
        return response
    return render(request, 'reports/report.html', {
        'filters': filters, 'back': 'reports', 'rows': rows, 'courses': courses,
        'present': marks.filter(status='P').count(), 'absent': marks.filter(status='A').count(),
    })
