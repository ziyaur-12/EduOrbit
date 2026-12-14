from accounts.access import school_id
from django.contrib import messages
from django.contrib.auth.mixins import PermissionRequiredMixin
from django.db.models.deletion import ProtectedError
from django.shortcuts import redirect
from django.views.generic import CreateView, UpdateView, DeleteView


class Access(PermissionRequiredMixin):
    def get_queryset(self):
        return super().get_queryset().filter(school_id=school_id(self.request.user))

    def get_permission_required(self):
        meta = self.model._meta
        return (*super().get_permission_required(), f'{meta.app_label}.view_{meta.model_name}')


class SaveMixin(Access):
    template_name = 'record_form.html'
    fields = '__all__'

    def form_valid(self, form):
        form.instance.school_id = school_id(self.request.user)
        field = 'name' if self.model._meta.model_name == 'course' else 'email'
        if self.get_queryset().exclude(pk=form.instance.pk).filter(
                **{field + '__iexact': form.cleaned_data[field]}).exists():
            form.add_error(field, 'Already registered at this school.')
            return self.form_invalid(form)
        response = super().form_valid(form)
        messages.success(self.request, 'Record saved.')
        return response


class Add(SaveMixin, CreateView):
    pass


class Edit(SaveMixin, UpdateView):
    pass


class Delete(Access, DeleteView):
    template_name = 'confirm.html'

    def form_valid(self, form):
        try:
            response = super().form_valid(form)
        except ProtectedError:
            messages.error(self.request, 'Reassign enrolled students before deleting this course.')
            return redirect(self.success_url)
        messages.success(self.request, 'Record deleted.')
        return response
