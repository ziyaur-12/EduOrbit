from django.contrib.auth import views as auth
from django.urls import path, reverse_lazy
from . import recovery, login_otp, activity, backups
from .views import settings, FirstPasswordChange

from . import management_views as manage

urlpatterns = [
    path('backups/', backups.dashboard, name='backups'),
    path('backups/<int:pk>/download/', backups.download, name='backup_download'),
    path('activity/', activity.history, name='activity'),
    path('manage/', manage.directory, name='directory'),
    path('manage/new/<str:kind>/', manage.provision, name='provision'),
    path('manage/<int:pk>/', manage.provision, name='links'),
    path('manage/<int:pk>/reset/', manage.credentials, {'action': 'reset'}, name='admin_reset'),
    path('manage/<int:pk>/email/', manage.credentials, {'action': 'email'}, name='admin_email'),
    path('manage/<int:pk>/toggle/', manage.toggle, name='toggle'),
    path('username/', recovery.request_email, {'username_only': True}, name='forgot_username'),
    path('reset/', recovery.request_email, name='password_reset'),
    path('reset/sent/', recovery.verify, name='password_reset_done'),
    path('reset/password/', recovery.new_password, name='password_reset_confirm'),
    path('reset/complete/', auth.PasswordResetCompleteView.as_view(
        template_name='accounts/reset_complete.html'), name='password_reset_complete'),
    path('settings/', settings, name='settings'),
    path('password/', FirstPasswordChange.as_view(
        template_name='accounts/settings.html', success_url=reverse_lazy('home'),
        extra_context={'password': True}), name='password'),
    path('login/', login_otp.PortalLogin.as_view(), name='login'),
    path('login/code/', login_otp.login_code, name='login_code'),
    path('logout/', auth.LogoutView.as_view(), name='logout'),
]
