import re

from django import forms
from courses.models import Course
from .models import Student


class StudentForm(forms.ModelForm):
    course_name = forms.CharField(
        label='Course or class', max_length=100,
        widget=forms.TextInput(attrs={'list': 'course-options', 'autocomplete': 'off'}),
    )

    class Meta:
        model = Student
        fields = ('name', 'roll_number', 'email', 'phone', 'course_name', 'section', 'gender', 'address')
        labels = {'email': 'Email (optional)', 'section': 'Section (optional)'}

    def __init__(self, *args, can_add_course=False, **kwargs):
        super().__init__(*args, **kwargs)
        self.can_add_course = can_add_course
        self.courses = Course.objects.filter(school_id=self.instance.school_id)
        field = self.fields['course_name']
        field.help_text = ('Choose an existing option or type a new name, such as Class 5. Enter the section separately.'
                           if can_add_course else 'Choose an existing course or class.')
        if self.instance.pk:
            self.initial['course_name'] = self.instance.course.name

    def clean_course_name(self):
        name = self.cleaned_data['course_name']
        if not self.can_add_course and not self.courses.filter(name__iexact=name).exists():
            raise forms.ValidationError('Ask an administrator to add this course or class first.')
        return name

    def clean_section(self):
        return self.cleaned_data['section'].upper()

    def clean_phone(self):
        phone = self.cleaned_data['phone']
        if not re.fullmatch(r'\+?[0-9]{7,15}', phone):
            raise forms.ValidationError('Enter 7 to 15 digits, optionally starting with +.')
        return phone

    def clean(self):
        data = super().clean()
        others = Student.objects.filter(school_id=self.instance.school_id).exclude(pk=self.instance.pk)
        for field in ('roll_number', 'email'):
            if data.get(field) and others.filter(**{field + '__iexact': data[field]}).exists():
                self.add_error(field, 'Already registered to another student.')
        return data
