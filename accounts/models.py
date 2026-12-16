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


class Activity(models.Model):
    class Category(models.TextChoices):
        ACCESS = 'access', 'Sign-in & security'
        ACCOUNT = 'account', 'School accounts'
        RECORD = 'record', 'School records'
        ATTENDANCE = 'attendance', 'Attendance'
        EXPORT = 'export', 'CSV downloads'

    school = models.ForeignKey(School, on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)
    actor = models.CharField(max_length=150)
    category = models.CharField(max_length=16, choices=Category.choices)
    action = models.CharField(max_length=80)
    target = models.CharField(max_length=255, blank=True)

    class Meta:
        ordering = ['-created_at', '-pk']
        indexes = [models.Index(fields=['school', '-created_at', '-id'])]


class Backup(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    creator = models.CharField(max_length=150)
    archive = models.BinaryField()
    size = models.PositiveIntegerField()
    records = models.PositiveIntegerField()

    class Meta:
        ordering = ['-pk']

    @property
    def filename(self):
        return f'eduorbit-{self.created_at:%Y%m%d-%H%M%S}-{self.pk}.eduorbit'
