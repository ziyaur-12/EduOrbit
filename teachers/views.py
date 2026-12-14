from accounts.access import school_id
from django.contrib.auth.decorators import permission_required
from django.db.models import Q
from django.shortcuts import render
from .models import Teacher


@permission_required('teachers.view_teacher', raise_exception=True)
def listing(request):
    query = request.GET.get('q', '').strip()
    records = Teacher.objects.filter(school_id=school_id(request.user)).filter(
        Q(name__icontains=query) | Q(subject__icontains=query) | Q(email__icontains=query))
    return render(request, 'teachers/list.html', {'records': records, 'query': query})
