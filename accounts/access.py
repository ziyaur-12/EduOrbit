from django.contrib.auth import logout
from django.contrib.auth.backends import ModelBackend
from django.shortcuts import redirect
from django.urls import reverse
from django.utils.cache import add_never_cache_headers
from courses.models import Course
from students.models import Student


def role(user):
    if user.is_superuser:
        return 'principal'
    return getattr(getattr(user, 'profile', None), 'role', None)


class PortalBackend(ModelBackend):
    def has_perm(self, user_obj, perm, obj=None):
        if not user_obj.is_active or obj is not None:
            return False
        kind = role(user_obj)
        if kind == 'principal':
            return perm.split('.')[0] in {'students', 'courses', 'teachers', 'attendance'}
        if kind in ('student', 'parent', 'teacher'):
            if perm == 'attendance.view_attendance':
                return True
            return kind == 'teacher' and perm in {
                'students.view_student', 'attendance.add_attendance', 'attendance.change_attendance'
            }
        return False


def school_id(user):
    return 1 if user.is_superuser else getattr(getattr(user, 'profile', None), 'school_id', None)


def students_for(user):
    students = Student.objects.filter(school_id=school_id(user), course__school_id=school_id(user)).select_related('course')
    kind = role(user)
    if kind == 'principal':
        return students
    if kind == 'teacher' and user.profile.teacher_id and user.profile.teacher.school_id == school_id(user):
        return students.filter(course__in=user.profile.classes.all())
    if kind == 'student':
        return students.filter(pk=user.profile.student_id)
    if kind == 'parent':
        return students.filter(guardians=user.profile)
    return students.none()


def courses_for(user):
    if role(user) == 'principal':
        return Course.objects.filter(school_id=school_id(user))
    if role(user) == 'teacher' and user.profile.teacher_id and user.profile.teacher.school_id == school_id(user):
        return user.profile.classes.filter(school_id=school_id(user))
    return Course.objects.filter(pk__in=students_for(user).values('course_id'))


class FirstLogin:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        user = request.user
        if (user.is_authenticated and role(user) == 'principal'
                and request.session.get('verified_admin') != user.pk):
            logout(request)
            return redirect('login')
        if user.is_authenticated and not user.is_superuser:
            if request.path_info.startswith('/admin/'):
                return redirect('home')
            if (getattr(getattr(user, 'profile', None), 'must_change_password', False)
                    and request.path_info not in (reverse('password'), reverse('logout'),
                                                  reverse('welcome'), reverse('welcome_alias'))):
                return redirect('password')
        response = self.get_response(request)
        if user.is_authenticated:
            add_never_cache_headers(response)
        return response
