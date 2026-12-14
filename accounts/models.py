from django.contrib.auth.models import User
from django.db import models


class School(models.Model):
    name = models.CharField(max_length=120, unique=True)

    def __str__(self):
        return self.name


class Profile(models.Model):
    school = models.ForeignKey('accounts.School', on_delete=models.PROTECT, default=1)
    class Role(models.TextChoices):
        PRINCIPAL = 'principal', 'Admin / Principal'
        TEACHER = 'teacher', 'Teacher'
        STUDENT = 'student', 'Student'
        PARENT = 'parent', 'Parent'

    user = models.OneToOneField(User, on_delete=models.CASCADE)
    role = models.CharField(max_length=12, choices=Role.choices)
    student = models.OneToOneField('students.Student', null=True, blank=True, on_delete=models.SET_NULL)
    teacher = models.OneToOneField('teachers.Teacher', null=True, blank=True, on_delete=models.SET_NULL)
    children = models.ManyToManyField('students.Student', blank=True, related_name='guardians')
    classes = models.ManyToManyField('courses.Course', blank=True)
    must_change_password = models.BooleanField(default=True)

    def __str__(self):
        return f'{self.user} · {self.get_role_display()}'
