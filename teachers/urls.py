from django.urls import path, reverse_lazy
from config import catalog
from .models import Teacher
from .views import listing

options = dict(model=Teacher, success_url=reverse_lazy('teachers'),
               extra_context={'back': 'teachers', 'kind': 'teacher'})
urlpatterns = [
    path('', listing, name='teachers'),
    path('add/', catalog.Add.as_view(permission_required='teachers.add_teacher', **options), name='add_teacher'),
    path('<int:pk>/edit/', catalog.Edit.as_view(permission_required='teachers.change_teacher', **options), name='edit_teacher'),
    path('<int:pk>/delete/', catalog.Delete.as_view(permission_required='teachers.delete_teacher', **options), name='delete_teacher'),
]
