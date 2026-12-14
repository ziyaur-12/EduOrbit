from django.urls import path, reverse_lazy
from config import catalog
from .models import Course
from .views import listing

options = dict(model=Course, success_url=reverse_lazy('courses'),
               extra_context={'back': 'courses', 'kind': 'course'})
urlpatterns = [
    path('', listing, name='courses'),
    path('add/', catalog.Add.as_view(permission_required='courses.add_course', **options), name='add_course'),
    path('<int:pk>/edit/', catalog.Edit.as_view(permission_required='courses.change_course', **options), name='edit_course'),
    path('<int:pk>/delete/', catalog.Delete.as_view(permission_required='courses.delete_course', **options), name='delete_course'),
]
