from django.urls import path
from . import views

urlpatterns = [
    path('welcome/', views.welcome, name='welcome'),
    path('students/<int:id>/', views.detail, name='student_detail'),
    path('', views.home, name='home'),
    path('add-student/', views.student_form, name='add_student'),
    path('students/', views.student_list, name='student_list'),
    path('edit-student/<int:id>/', views.student_form, name='edit_student'),
    path('delete-student/<int:id>/', views.delete_student, name='delete_student'),
    path('search/', views.student_list, name='search_student'),
]