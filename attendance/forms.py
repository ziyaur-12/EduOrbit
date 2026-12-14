from django import forms
from django.utils.timezone import localdate
from courses.models import Course
from students.models import Student
from .models import Attendance
from accounts.access import students_for, courses_for, role


class StudentChoice(forms.ModelChoiceField):
    def label_from_instance(self, obj):
        return f'{obj.roll_number} · {obj.name}'


class ScopedStudents:
    def __init__(self, *args, user, **kwargs):
        super().__init__(*args, **kwargs)
        self.students = students_for(user).order_by('name')
        self.fields['student'].queryset = self.students
        if 'course' in self.fields:
            self.fields['course'].queryset = courses_for(user)
            if role(user) in ('student', 'parent'):
                del self.fields['course']
                if role(user) == 'student' or self.students.count() <= 1:
                    del self.fields['student']
                else:
                    self.fields['student'].label = 'Child'
                    self.fields['student'].empty_label = 'All my children'


class MarkForm(ScopedStudents, forms.ModelForm):
    student = StudentChoice(Student.objects.order_by('name'))
    date = forms.DateField(initial=localdate, widget=forms.DateInput(attrs={'type': 'date'}))

    def clean_date(self):
        return checked_date(self.cleaned_data['date'])

    class Meta:
        model = Attendance
        fields = '__all__'
        error_messages = {'__all__': {'unique_together': 'Attendance already marked. Edit the existing entry.'}}


class Filters(ScopedStudents, forms.Form):
    course = forms.ModelChoiceField(Course.objects.all(), required=False)
    student = StudentChoice(Student.objects.order_by('name'), required=False)
    start = forms.DateField(required=False, widget=forms.DateInput(attrs={'type': 'date'}))
    end = forms.DateField(required=False, widget=forms.DateInput(attrs={'type': 'date'}))

    def clean(self):
        data = super().clean()
        if data.get('start') and data.get('end') and data['start'] > data['end']:
            raise forms.ValidationError('Start date must be on or before end date.')
        return data

    def results(self):
        if not self.is_valid():
            return Student.objects.none(), Attendance.objects.none()
        data = self.cleaned_data
        students = self.students
        if data.get('course'):
            students = students.filter(course=data['course'])
        if data.get('student'):
            students = students.filter(pk=data['student'].pk)
        marks = Attendance.objects.select_related('student').filter(student__in=students)
        if data['start']:
            marks = marks.filter(date__gte=data['start'])
        if data['end']:
            marks = marks.filter(date__lte=data['end'])
        return students, marks


class SectionFilter(forms.Form):
    section = forms.ChoiceField(required=False)

    def __init__(self, *args, user, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['course'].queryset = courses_for(user)
        options = students_for(user).order_by('section').values_list('section', flat=True).distinct()
        self.fields['section'].choices = [('', 'All sections')] + [
            (value or '__blank__', value or 'No section') for value in options]

    def roster(self, user):
        rows = students_for(user)
        if self.cleaned_data['course']:
            rows = rows.filter(course=self.cleaned_data['course'])
        section = self.cleaned_data['section']
        if section:
            rows = rows.filter(section='' if section == '__blank__' else section)
        return rows.order_by('course__name', 'section', 'roll_number')


class SheetFilter(SectionFilter):
    field_order = ['course', 'section', 'month']
    course = forms.ModelChoiceField(Course.objects.none(), label='Class', required=False, empty_label='All classes')
    month = forms.DateField(input_formats=['%Y-%m'], widget=forms.DateInput(
        format='%Y-%m', attrs={'type': 'month'}))


class ClassDay(SectionFilter):
    field_order = ['course', 'section', 'date']
    course = forms.ModelChoiceField(Course.objects.none(), label='Class')
    date = forms.DateField(widget=forms.DateInput(attrs={'type': 'date'}))

    def __init__(self, *args, user, **kwargs):
        super().__init__(*args, user=user, **kwargs)
        self.fields['date'].widget.attrs['max'] = localdate().isoformat()

    def clean_date(self):
        return checked_date(self.cleaned_data['date'])


def checked_date(day):
    if day > localdate():
        raise forms.ValidationError('Choose today or an earlier date.')
    return day
