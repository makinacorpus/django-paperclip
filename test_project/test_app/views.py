from django.contrib import messages
from django.urls import reverse, reverse_lazy
from django.views.generic import (
    CreateView,
    DeleteView,
    DetailView,
    ListView,
    UpdateView,
)

from .models import TestObject


class TestObjectListView(ListView):
    model = TestObject
    template_name = "test_app/testobject_list.html"


class TestObjectCreateView(CreateView):
    model = TestObject
    fields = ["name"]
    template_name = "test_app/testobject_form.html"
    success_url = reverse_lazy("testobject_list")

    def form_valid(self, form):
        messages.success(self.request, f'Objet "{form.instance.name}" créé.')
        return super().form_valid(form)


class TestObjectUpdateView(UpdateView):
    model = TestObject
    fields = ["name"]
    template_name = "test_app/testobject_form.html"
    success_url = reverse_lazy("testobject_list")

    def form_valid(self, form):
        messages.success(self.request, f'Objet "{form.instance.name}" modifié.')
        return super().form_valid(form)


class TestObjectDeleteView(DeleteView):
    model = TestObject
    template_name = "test_app/testobject_confirm_delete.html"
    success_url = reverse_lazy("testobject_list")

    def form_valid(self, form):
        messages.success(self.request, f'Objet "{self.object.name}" supprimé.')
        return super().form_valid(form)


class TestView(DetailView):
    model = TestObject
    template_name = "test_app/testobject_detail.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["attachment_form_next"] = reverse(
            "testobject_detail", kwargs={"pk": self.object.pk}
        )
        return context


class TestNormalView(DetailView):
    model = TestObject
    template_name = "test_app/testobject_detail.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["attachment_form_next"] = reverse(
            "testobject_detail_normal", kwargs={"pk": self.object.pk}
        )
        return context


class TestBootstrap4View(DetailView):
    model = TestObject
    template_name = "test_app/testobject_detail_bootstrap4.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["attachment_form_next"] = reverse(
            "testobject_detail_bootstrap4", kwargs={"pk": self.object.pk}
        )
        return context


class TestBootstrap5View(DetailView):
    model = TestObject
    template_name = "test_app/testobject_detail_bootstrap5.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["attachment_form_next"] = reverse(
            "testobject_detail_bootstrap5", kwargs={"pk": self.object.pk}
        )
        return context
