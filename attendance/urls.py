from django.urls import path
from . import views, sheet

urlpatterns = [
    path('sheet/', sheet.monthly, name='sheet'),
    path('class/', views.bulk, name='bulk'),
    path('', views.history, name='attendance'),
    path('mark/', views.mark, name='mark'),
    path('<int:pk>/edit/', views.mark, name='edit_mark'),
]
