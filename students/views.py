from teachers.models import Teacher
from accounts.models import School
from accounts.dashboard import learner_dashboard
from accounts.activity import record
from django.contrib.auth.decorators import login_not_required, permission_required
from accounts.access import students_for, courses_for, school_id, role
from django.core.exceptions import PermissionDenied
from django.contrib import messages
from django.db import transaction
from django.db.models import Q, Count
from django.utils.timezone import localdate
from .forms import StudentForm
from django.shortcuts import get_object_or_404, render, redirect
from .models import Student


@login_not_required
def welcome(request):
    return render(request, 'landing.html', {'landing': True})


# Dashboard
def home(request):
    if role(request.user) in ('student', 'parent'):
        return learner_dashboard(request)
    if role(request.user) == 'teacher':
        return render(request, 'accounts/teacher.html', {
            'classes': courses_for(request.user).annotate(total=Count('student')),
            'teacher': request.user.profile.teacher,
        })
    students = students_for(request.user)
    total_students = students.count()
    today = localdate()
    sections = list(students.values('course_id', 'course__name', 'section').annotate(
        total=Count('pk', distinct=True),
        present=Count('attendance', filter=Q(attendance__date=today, attendance__status='P')),
        absent=Count('attendance', filter=Q(attendance__date=today, attendance__status='A')),
    ).order_by('course__name', 'section'))
    enrolled = {row['course_id'] for row in sections}
    for course in courses_for(request.user).exclude(pk__in=enrolled):
        sections.append(dict(course_id=course.pk, course__name=course.name, section='',
                             total=0, present=0, absent=0))
    for row in sections:
        row['pending'] = row['total'] - row['present'] - row['absent']

    return render(request, 'students/home.html', {
        'sections': sections, 'today': today,
        'school': School.objects.filter(pk=school_id(request.user)).first(),
        'total_teachers': Teacher.objects.filter(school_id=school_id(request.user)).count(),
        'total_courses': courses_for(request.user).count(),
        'total_students': total_students,
        'genders': [(g, students_for(request.user).filter(gender=g).count()) for g, _ in Student.GENDER_CHOICES]
    })



@permission_required('students.view_student', raise_exception=True)
def student_form(request, id=None):
    action = 'change' if id is not None else 'add'
    if not request.user.has_perm(f'students.{action}_student'):
        raise PermissionDenied
    student = get_object_or_404(students_for(request.user), pk=id) if id is not None else None
    if student is None:
        student = Student(school_id=school_id(request.user))
    can_add = request.user.has_perm('courses.add_course')
    form = StudentForm(request.POST if request.method == 'POST' else None,
                       instance=student, can_add_course=can_add)
    if form.is_valid():
        name = form.cleaned_data['course_name']
        with transaction.atomic():
            if can_add:
                course, created = form.courses.get_or_create(
                    name__iexact=name, defaults={'name': name, 'school_id': student.school_id})
            else:
                course = get_object_or_404(form.courses, name__iexact=name)
            if can_add and created:
                record(request.user, 'record', 'Course created', course.name)
            form.instance.course = course
            form.save()
            record(request.user, 'record', 'Student updated' if id is not None else 'Student created',
                   f'Roll {student.roll_number}')
        messages.success(request, 'Student saved.')
        return redirect('student_list')
    page = 'edit_student' if id is not None else 'add_student'
    return render(request, f'students/{page}.html', {'form': form})


@permission_required('students.view_student', raise_exception=True)
def student_list(request):
    query = request.GET.get('q', '').strip()
    students = students_for(request.user).order_by('-created_at')
    course_id = request.GET.get('course', '')
    if course_id:
        if not course_id.isdecimal() or len(course_id) > 18:
            raise PermissionDenied
        students = students.filter(course=get_object_or_404(courses_for(request.user), pk=course_id))
    if 'section' in request.GET:
        students = students.filter(section=request.GET['section'])
    gender = request.GET.get('gender')
    if gender:
        students = students.filter(gender=gender)
    if query:
        students = students.filter(Q(name__icontains=query) | Q(roll_number__icontains=query)
                                   | Q(email__icontains=query))
    return render(request, 'students/student_list.html', {'students': students, 'query': query, 'gender': gender})


@permission_required('students.view_student', raise_exception=True)
def detail(request, id):
    return render(request, 'students/student_detail.html', {'student': get_object_or_404(students_for(request.user), pk=id)})


# Delete Student
@permission_required(('students.view_student', 'students.delete_student'), raise_exception=True)
def delete_student(request, id):
    student = get_object_or_404(students_for(request.user), pk=id)
    if request.method != 'POST':
        return render(request, 'confirm.html', {'object': student, 'back': 'student_list'})
    with transaction.atomic():
        student.delete()
        record(request.user, 'record', 'Student deleted', f'Roll {student.roll_number}')
    messages.success(request, 'Student deleted.')
    return redirect('student_list')

