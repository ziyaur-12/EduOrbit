from django.db import models


class Student(models.Model):
    school = models.ForeignKey('accounts.School', on_delete=models.PROTECT, default=1, editable=False)

    GENDER_CHOICES = [
        ('Male', 'Male'),
        ('Female', 'Female'),
        ('Other', 'Other'),
    ]

    name = models.CharField(max_length=100)
    roll_number = models.CharField(max_length=20)
    email = models.EmailField(blank=True, null=True)
    phone = models.CharField(max_length=15)
    course = models.ForeignKey('courses.Course', on_delete=models.PROTECT)
    section = models.CharField(max_length=30, blank=True)
    gender = models.CharField(max_length=10, choices=GENDER_CHOICES)
    address = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint('school', models.functions.Lower('roll_number'), name='school_roll'),
            models.UniqueConstraint('school', models.functions.Lower('email'), name='school_email'),
        ]

    def __str__(self):
        return self.name