from django.urls import path

from paperclip.views import add_attachment
from test_project.test_app.forms import TestAttachmentForm

from .views import (
    TestBootstrap4View,
    TestBootstrap5View,
    TestNormalView,
    TestObjectCreateView,
    TestObjectDeleteView,
    TestObjectListView,
    TestObjectUpdateView,
    TestView,
)

urlpatterns = [
    path("", TestObjectListView.as_view(), name="testobject_list"),
    path("test_object/add/", TestObjectCreateView.as_view(), name="testobject_create"),
    path(
        "test_object/<int:pk>/",
        TestView.as_view(),
        kwargs={"attachment_form": TestAttachmentForm},
        name="testobject_detail",
    ),
    path(
        "test_object/<int:pk>/normal/",
        TestNormalView.as_view(),
        kwargs={"attachment_form": TestAttachmentForm},
        name="testobject_detail_normal",
    ),
    path(
        "test_object/<int:pk>/bootstrap4/",
        TestBootstrap4View.as_view(),
        kwargs={"attachment_form": TestAttachmentForm},
        name="testobject_detail_bootstrap4",
    ),
    path(
        "test_object/<int:pk>/bootstrap5/",
        TestBootstrap5View.as_view(),
        kwargs={"attachment_form": TestAttachmentForm},
        name="testobject_detail_bootstrap5",
    ),
    path(
        "test_object/<int:pk>/edit/",
        TestObjectUpdateView.as_view(),
        name="testobject_update",
    ),
    path(
        "test_object/<int:pk>/delete/",
        TestObjectDeleteView.as_view(),
        name="testobject_delete",
    ),
    path(
        "paperclip/add-with-redirect/<str:app_label>/<str:model_name>/<int:pk>/",
        add_attachment,
        kwargs={"attachment_form": TestAttachmentForm},
        name="extra_add_attachment",
    ),
]
