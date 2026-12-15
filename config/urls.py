from django.contrib import admin
from django.urls import path, include
from django.views.generic import RedirectView

urlpatterns = [
    path('reports/', include('reports.urls')),
    path('attendance/', include('attendance.urls')),
    path('teachers/', include('teachers.urls')),
    path('courses/', include('courses.urls')),
    path('accounts/', include('accounts.urls')),
    path('admin/login/', RedirectView.as_view(pattern_name='login')),
    path('admin/', admin.site.urls),
    path('', include('students.urls')),
]