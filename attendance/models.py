from django.db import models


class Attendance(models.Model):
    STATUS = [('P', 'Present'), ('A', 'Absent')]
    student = models.ForeignKey('students.Student', on_delete=models.CASCADE)
    date = models.DateField()
    status = models.CharField(max_length=1, choices=STATUS)

    class Meta:
        ordering = ['-date', 'student__name']
        constraints = [
            models.UniqueConstraint(fields=['student', 'date'], name='one_mark_per_day'),
            models.CheckConstraint(condition=models.Q(status__in=['P', 'A']), name='valid_mark'),
        ]

    def __str__(self):
        return f'{self.student} · {self.date} · {self.get_status_display()}'
