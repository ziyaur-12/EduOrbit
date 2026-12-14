from django.contrib.auth import views as auth
from django.urls import path, reverse_lazy
from .views import EmailResetView, settings, FirstPasswordChange

from . import management_views as manage

urlpatterns = [
    path('manage/', manage.directory, name='directory'),
    path('manage/new/<str:kind>/', manage.provision, name='provision'),
    path('manage/<int:pk>/', manage.provision, name='links'),
    path('manage/<int:pk>/toggle/', manage.toggle, name='toggle'),
    path('reset/', EmailResetView.as_view(
        template_name='accounts/reset.html',
        email_template_name='accounts/reset_email.txt',
        subject_template_name='accounts/reset_subject.txt'), name='password_reset'),
    path('reset/sent/', auth.PasswordResetDoneView.as_view(
        template_name='accounts/reset_sent.html'), name='password_reset_done'),
    path('reset/<uidb64>/<token>/', auth.PasswordResetConfirmView.as_view(
        template_name='accounts/reset_confirm.html'), name='password_reset_confirm'),
    path('reset/complete/', auth.PasswordResetCompleteView.as_view(
        template_name='accounts/reset_complete.html'), name='password_reset_complete'),
    path('settings/', settings, name='settings'),
    path('password/', FirstPasswordChange.as_view(
        template_name='accounts/settings.html', success_url=reverse_lazy('home'),
        extra_context={'password': True}), name='password'),
    path('login/', auth.LoginView.as_view(template_name='accounts/login.html', redirect_field_name=None, redirect_authenticated_user=True), name='login'),
    path('logout/', auth.LogoutView.as_view(), name='logout'),
]
