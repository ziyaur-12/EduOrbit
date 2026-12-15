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


class Recovery(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    window_start = models.DateTimeField()
    sent = models.PositiveSmallIntegerField(default=0)
    last_username = models.DateTimeField(null=True)
    last_sent = models.DateTimeField(null=True)
    challenge = models.CharField(max_length=64, blank=True)
    digest = models.CharField(max_length=64, blank=True)
    attempts = models.PositiveSmallIntegerField(default=0)
    expires = models.DateTimeField(null=True)


class LoginChallenge(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    nonce = models.CharField(max_length=64)
    digest = models.CharField(max_length=64)
    sent_at = models.DateTimeField()
    attempts = models.PositiveSmallIntegerField(default=0)
    window_start = models.DateTimeField()
    sent = models.PositiveSmallIntegerField(default=0)


class LoginLimit(models.Model):
    key = models.CharField(max_length=64, primary_key=True)
    failures = models.PositiveSmallIntegerField(default=0)
    expires = models.DateTimeField(db_index=True)
