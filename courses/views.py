from accounts.access import school_id
from django.contrib.auth.decorators import permission_required
from django.db.models import Count
from django.shortcuts import render
from .models import Course


@permission_required('courses.view_course', raise_exception=True)
def listing(request):
    query = request.GET.get('q', '').strip()
    records = Course.objects.filter(school_id=school_id(request.user)).annotate(total=Count('student'))
    return render(request, 'courses/list.html', {'records': records, 'query': query})
