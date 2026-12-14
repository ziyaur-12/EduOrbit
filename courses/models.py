from django.db import models


class Course(models.Model):
    school = models.ForeignKey('accounts.School', on_delete=models.PROTECT, default=1, editable=False)
    name = models.CharField(max_length=100)

    class Meta:
        ordering = ['name']
        constraints = [
            models.UniqueConstraint('school', models.functions.Lower('name'), name='courses_unique_lower')
        ]

    def __str__(self):
        return self.name
