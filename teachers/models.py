from django.db import models


class Teacher(models.Model):
    school = models.ForeignKey('accounts.School', on_delete=models.PROTECT, default=1, editable=False)
    name = models.CharField(max_length=100)

    email = models.EmailField()
    subject = models.CharField(max_length=100)

    class Meta:
        ordering = ['name']
        constraints = [
            models.UniqueConstraint('school', models.functions.Lower('email'), name='teachers_unique_lower')
        ]

    def __str__(self):
        return self.name
