from django.contrib import admin
from .models import School, Profile


@admin.register(School)
class SchoolAdmin(admin.ModelAdmin):
    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(Profile)
class PrincipalAdmin(admin.ModelAdmin):
    list_display = ('user', 'school', 'role')
    fields = ('user', 'school', 'role', 'must_change_password')

    def get_queryset(self, request):
        return super().get_queryset(request).filter(role='principal')

    def formfield_for_dbfield(self, db_field, request, **kwargs):
        if db_field.name == 'role':
            kwargs['choices'] = [('principal', 'Admin / Principal')]
        if db_field.name == 'user':
            kwargs['queryset'] = db_field.related_model.objects.filter(is_superuser=False, is_staff=False)
        return super().formfield_for_dbfield(db_field, request, **kwargs)
