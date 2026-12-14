from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    path('reports/', include('reports.urls')),
    path('attendance/', include('attendance.urls')),
    path('teachers/', include('teachers.urls')),
    path('courses/', include('courses.urls')),
    path('accounts/', include('accounts.urls')),
    path('admin/', admin.site.urls),
    path('', include('students.urls')),
]