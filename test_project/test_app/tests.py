import importlib
import os
from io import BytesIO, StringIO
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch

from django.contrib.auth.models import Permission, User
from django.contrib.messages import get_messages
from django.core.exceptions import ValidationError
from django.core.files.images import get_image_dimensions
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.core.management.base import CommandError
from django.template import Context, Template
from django.test import RequestFactory, TestCase, override_settings
from django.urls import reverse
from PIL import Image

import paperclip.forms
import paperclip.models
import paperclip.settings
from paperclip.management.commands.clean_attachments import path_cmp
from paperclip.models import random_suffix_regexp
from paperclip.settings import get_attachment_model, get_filetype_model
from paperclip.templatetags.attachments_tags import delete_attachment_others, icon_name
from paperclip.utils import is_an_image, mimetype
from paperclip.validators import FileMimetypeValidator, FileValidator
from paperclip.views import update_attachment

from .models import License, TestObject


@override_settings(MEDIA_ROOT=TemporaryDirectory().name)
class ViewTestCase(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(
            "foo_user",
            password="foo_password",
            last_name="foo lastname",
            first_name="foo firstname",
        )
        cls.object = TestObject.objects.create(name="foo object")
        cls.filetype = get_filetype_model().objects.create(type="foo filetype")

        file = BytesIO(b"File content")
        file.name = "foo_file.txt"
        file.seek(0)
        cls.attachment = get_attachment_model().objects.create(
            content_object=cls.object,
            filetype=cls.filetype,
            attachment_file=SimpleUploadedFile(
                file.name, file.read(), content_type="text/plain"
            ),
            creator=cls.user,
            author="foo author",
            title="foo title",
            legend="foo legend",
            starred=True,
        )
        cls.pk = cls.object.pk

    def test_detail_not_logged(self):
        response = self.client.get(f"/test_object/{self.pk}/")
        self.assertContains(response, "You are not allowed to see attachments.")

    def test_detail_without_perm(self):
        self.client.login(username="foo_user", password="foo_password")
        response = self.client.get(f"/test_object/{self.pk}/")
        self.assertContains(response, "You are not allowed to see attachments.")

    @override_settings(PAPERCLIP_TEMPLATE_PACK=None)
    def test_detail_view(self):
        perm = Permission.objects.get(codename="read_attachment")
        self.user.user_permissions.add(perm)
        self.client.login(username="foo_user", password="foo_password")
        response = self.client.get(f"/test_object/{self.pk}/")
        self.assertTemplateUsed(response, "paperclip/attachment_list.html")
        self.assertTemplateUsed(response, "paperclip/_attachment_table.html")
        self.assertTemplateNotUsed(
            response, "paperclip/bootstrap4/attachment_list.html"
        )
        self.assertTemplateNotUsed(
            response, "paperclip/bootstrap4/_attachment_table.html"
        )
        self.assertTemplateNotUsed(
            response, "paperclip/bootstrap5/attachment_list.html"
        )
        self.assertTemplateNotUsed(
            response, "paperclip/bootstrap5/_attachment_table.html"
        )
        self.assertContains(response, "Attached files")
        self.assertContains(response, "foo title")
        self.assertContains(response, "foo-title")
        self.assertContains(response, ".txt")
        self.assertContains(response, "foo legend")
        self.assertContains(response, "foo author")
        self.assertContains(response, "star-on.svg")

    @override_settings(PAPERCLIP_TEMPLATE_PACK="bootstrap4")
    def test_detail_view_bootstrap4(self):
        perm_read = Permission.objects.get(codename="read_attachment")
        perm_add = Permission.objects.get(codename="add_attachment")
        perm_change = Permission.objects.get(codename="change_attachment")
        perm_delete = Permission.objects.get(codename="delete_attachment")
        self.user.user_permissions.add(perm_read, perm_add, perm_change, perm_delete)
        self.client.login(username="foo_user", password="foo_password")
        response = self.client.get(f"/test_object/{self.pk}/")
        self.assertTemplateUsed(response, "paperclip/bootstrap4/attachment_list.html")
        self.assertTemplateUsed(response, "paperclip/bootstrap4/_attachment_table.html")
        self.assertTemplateUsed(response, "paperclip/bootstrap4/_attachment_form.html")
        self.assertContains(response, "table-responsive")
        self.assertContains(response, "table-striped")
        self.assertContains(response, ">Name</th>")
        self.assertContains(response, ">Updated on</th>")
        self.assertNotContains(response, ">Insertion date</th>")
        self.assertContains(response, "btn-outline-secondary dropdown-toggle")
        self.assertContains(response, 'data-boundary="window"')
        self.assertContains(response, "dropdown-menu")
        self.assertContains(response, "dropdown-item update-action")
        self.assertContains(response, "dropdown-item text-danger delete-action")
        self.assertContains(response, 'id="attachment-form-modal"')
        self.assertContains(response, "modal-dialog-scrollable")
        self.assertContains(response, "attachment-modal-submit")
        self.assertContains(response, 'id="attachment-lightbox-modal"')
        self.assertContains(response, "add-attachment-action")
        self.assertContains(response, "attachment-file-preview")
        self.assertContains(response, "form-group row")
        self.assertContains(response, "form-control")
        self.assertContains(response, "custom-file-input")
        self.assertContains(response, "custom-control-input")
        self.assertContains(response, "btn-primary")
        self.assertContains(response, 'data-dismiss="modal"')
        response_update = self.client.get(f"/paperclip/update/{self.attachment.pk}/")
        self.assertTemplateUsed(
            response_update, "paperclip/bootstrap4/_attachment_form.html"
        )
        self.assertContains(response_update, "attachment-file-preview")
        self.assertContains(response_update, "attachment-readonly-info")
        self.assertContains(response_update, "Current file")
        self.assertContains(response_update, "Creator")
        self.assertContains(response_update, "Insertion date")
        self.assertContains(response_update, "Updated on")
        self.assertContains(response_update, "MIME type")
        self.assertContains(response_update, "Starred")

    @override_settings(CRISPY_TEMPLATE_PACK="bootstrap4")
    def test_detail_view_uses_crispy_bootstrap4_fallback(self):
        perm_read = Permission.objects.get(codename="read_attachment")
        self.user.user_permissions.add(perm_read)
        self.client.login(username="foo_user", password="foo_password")
        response = self.client.get(f"/test_object/{self.pk}/")
        self.assertTemplateUsed(response, "paperclip/bootstrap4/attachment_list.html")
        self.assertTemplateUsed(response, "paperclip/bootstrap4/_attachment_table.html")

    @override_settings(CRISPY_TEMPLATE_PACK="bootstrap4", PAPERCLIP_TEMPLATE_PACK=None)
    def test_paperclip_template_pack_overrides_crispy_none(self):
        perm_read = Permission.objects.get(codename="read_attachment")
        self.user.user_permissions.add(perm_read)
        self.client.login(username="foo_user", password="foo_password")
        response = self.client.get(f"/test_object/{self.pk}/")
        self.assertTemplateUsed(response, "paperclip/attachment_list.html")
        self.assertTemplateNotUsed(
            response, "paperclip/bootstrap4/attachment_list.html"
        )

    @override_settings(
        CRISPY_TEMPLATE_PACK="bootstrap3", PAPERCLIP_TEMPLATE_PACK="bootstrap4"
    )
    def test_paperclip_template_pack_overrides_crispy_bootstrap4(self):
        perm_read = Permission.objects.get(codename="read_attachment")
        self.user.user_permissions.add(perm_read)
        self.client.login(username="foo_user", password="foo_password")
        response = self.client.get(f"/test_object/{self.pk}/")
        self.assertTemplateUsed(response, "paperclip/bootstrap4/attachment_list.html")

    @override_settings(PAPERCLIP_TEMPLATE_PACK="bootstrap4")
    def test_add_view_get_returns_fresh_filetypes(self):
        perm = Permission.objects.get(codename="add_attachment")
        self.user.user_permissions.add(perm)
        self.client.login(username="foo_user", password="foo_password")
        get_filetype_model().objects.create(type="Brand new filetype")
        response = self.client.get(
            f"/paperclip/add-for/test_app/testobject/{self.pk}/?next=/foo-url/"
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Brand new filetype")
        self.assertContains(response, 'value="/foo-url/"')

    @override_settings(PAPERCLIP_TEMPLATE_PACK="bootstrap4")
    def test_detail_view_bootstrap4_image_lightbox(self):
        perm_read = Permission.objects.get(codename="read_attachment")
        self.user.user_permissions.add(perm_read)
        self.client.login(username="foo_user", password="foo_password")
        image_file = BytesIO()
        Image.new("RGB", size=(100, 100), color=(0, 128, 255)).save(image_file, "png")
        image_file.seek(0)
        get_attachment_model().objects.create(
            content_object=self.object,
            filetype=self.filetype,
            attachment_file=SimpleUploadedFile(
                "photo.png", image_file.read(), content_type="image/png"
            ),
            creator=self.user,
            author="Jane Doe",
            title="Lake View",
            legend="Sunset on lake",
        )
        response = self.client.get(f"/test_object/{self.pk}/")
        self.assertContains(response, "attachment-lightbox-trigger")
        self.assertContains(response, 'data-title="Lake View"')
        self.assertContains(response, 'data-legend="Sunset on lake"')
        self.assertContains(response, 'data-author="Jane Doe"')

    @override_settings(PAPERCLIP_TEMPLATE_PACK="bootstrap5")
    def test_detail_view_bootstrap5(self):
        perm_read = Permission.objects.get(codename="read_attachment")
        perm_add = Permission.objects.get(codename="add_attachment")
        perm_change = Permission.objects.get(codename="change_attachment")
        perm_delete = Permission.objects.get(codename="delete_attachment")
        self.user.user_permissions.add(perm_read, perm_add, perm_change, perm_delete)
        self.client.login(username="foo_user", password="foo_password")
        response = self.client.get(f"/test_object/{self.pk}/")
        self.assertTemplateUsed(response, "paperclip/bootstrap5/attachment_list.html")
        self.assertTemplateUsed(response, "paperclip/bootstrap5/_attachment_table.html")
        self.assertTemplateUsed(response, "paperclip/bootstrap5/_attachment_form.html")
        self.assertContains(response, "table-responsive")
        self.assertContains(response, "table-striped")
        self.assertContains(response, 'thead class="table-light"')
        self.assertContains(response, ">Name</th>")
        self.assertContains(response, ">Updated on</th>")
        self.assertNotContains(response, ">Insertion date</th>")
        self.assertContains(response, "btn-outline-secondary dropdown-toggle")
        self.assertContains(response, 'data-bs-toggle="dropdown"')
        self.assertContains(response, 'data-bs-popper-config=\'{"strategy":"fixed"}\'')
        self.assertContains(response, "dropdown-menu dropdown-menu-end")
        self.assertContains(response, "dropdown-item update-action")
        self.assertContains(response, "dropdown-item text-danger delete-action")
        self.assertContains(response, 'id="attachment-form-modal"')
        self.assertContains(response, "modal-dialog-scrollable")
        self.assertContains(response, "attachment-modal-submit")
        self.assertContains(response, 'id="attachment-lightbox-modal"')
        self.assertContains(response, "add-attachment-action")
        self.assertContains(response, 'data-bs-toggle="modal"')
        self.assertContains(response, 'data-bs-target="#attachment-form-modal"')
        self.assertContains(response, "btn-close")
        self.assertContains(response, "visually-hidden")
        self.assertContains(response, "attachment-file-preview")
        self.assertContains(response, "form-control")
        self.assertContains(response, "form-check-input")
        self.assertContains(response, "btn-primary")
        self.assertContains(response, 'data-bs-dismiss="modal"')
        response_update = self.client.get(f"/paperclip/update/{self.attachment.pk}/")
        self.assertTemplateUsed(
            response_update, "paperclip/bootstrap5/_attachment_form.html"
        )
        self.assertContains(response_update, "attachment-file-preview")
        self.assertContains(response_update, "attachment-readonly-info")
        self.assertContains(response_update, "Current file")
        self.assertContains(response_update, "Creator")
        self.assertContains(response_update, "Insertion date")
        self.assertContains(response_update, "Updated on")
        self.assertContains(response_update, "MIME type")
        self.assertContains(response_update, "Starred")

    def test_detail_view_bootstrap5_demo_route(self):
        perm_read = Permission.objects.get(codename="read_attachment")
        perm_add = Permission.objects.get(codename="add_attachment")
        self.user.user_permissions.add(perm_read, perm_add)
        self.client.login(username="foo_user", password="foo_password")
        response = self.client.get(f"/test_object/{self.pk}/bootstrap5/")
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "test_app/testobject_detail_bootstrap5.html")
        self.assertTemplateUsed(response, "paperclip/bootstrap5/attachment_list.html")
        self.assertTemplateUsed(response, "paperclip/bootstrap5/_attachment_table.html")
        self.assertTemplateUsed(response, "paperclip/bootstrap5/_attachment_form.html")
        self.assertContains(response, "bootstrap-5-confirm.js")
        self.assertNotContains(response, "jquery")

        # Navigating from /bootstrap5/ to /bootstrap4/ must use bootstrap4 templates
        response_bs4 = self.client.get(
            f"/test_object/{self.pk}/bootstrap4/",
            HTTP_REFERER=f"http://testserver/test_object/{self.pk}/bootstrap5/",
        )
        self.assertEqual(response_bs4.status_code, 200)
        self.assertTemplateUsed(
            response_bs4, "paperclip/bootstrap4/attachment_list.html"
        )
        self.assertTemplateNotUsed(
            response_bs4, "paperclip/bootstrap5/attachment_list.html"
        )

    @override_settings(CRISPY_TEMPLATE_PACK="bootstrap5")
    def test_detail_view_uses_crispy_bootstrap5_fallback(self):
        perm_read = Permission.objects.get(codename="read_attachment")
        self.user.user_permissions.add(perm_read)
        self.client.login(username="foo_user", password="foo_password")
        response = self.client.get(f"/test_object/{self.pk}/")
        self.assertTemplateUsed(response, "paperclip/bootstrap5/attachment_list.html")
        self.assertTemplateUsed(response, "paperclip/bootstrap5/_attachment_table.html")

    @override_settings(
        CRISPY_TEMPLATE_PACK="bootstrap4", PAPERCLIP_TEMPLATE_PACK="bootstrap5"
    )
    def test_paperclip_template_pack_overrides_crispy_bootstrap5(self):
        perm_read = Permission.objects.get(codename="read_attachment")
        self.user.user_permissions.add(perm_read)
        self.client.login(username="foo_user", password="foo_password")
        response = self.client.get(f"/test_object/{self.pk}/")
        self.assertTemplateUsed(response, "paperclip/bootstrap5/attachment_list.html")

    @override_settings(PAPERCLIP_TEMPLATE_PACK="bootstrap5")
    def test_detail_view_bootstrap5_image_lightbox(self):
        perm_read = Permission.objects.get(codename="read_attachment")
        self.user.user_permissions.add(perm_read)
        self.client.login(username="foo_user", password="foo_password")
        image_file = BytesIO()
        Image.new("RGB", size=(100, 100), color=(0, 128, 255)).save(image_file, "png")
        image_file.seek(0)
        get_attachment_model().objects.create(
            content_object=self.object,
            filetype=self.filetype,
            attachment_file=SimpleUploadedFile(
                "photo_bs5.png", image_file.read(), content_type="image/png"
            ),
            creator=self.user,
            author="Jane Doe",
            title="Lake View BS5",
            legend="Sunset on lake",
        )
        response = self.client.get(f"/test_object/{self.pk}/")
        self.assertContains(response, "attachment-lightbox-trigger")
        self.assertContains(response, 'data-title="Lake View BS5"')
        self.assertContains(response, 'data-legend="Sunset on lake"')
        self.assertContains(response, 'data-author="Jane Doe"')

    @override_settings(PAPERCLIP_TEMPLATE_PACK="bootstrap5")
    def test_add_view_ajax_bootstrap5(self):
        perm = Permission.objects.get(codename="add_attachment")
        self.user.user_permissions.add(perm)
        self.client.login(username="foo_user", password="foo_password")

        f = SimpleUploadedFile("file.txt", b"file_content")
        response = self.client.post(
            f"/paperclip/add-for/test_app/testobject/{self.pk}/",
            {
                "embed": "File",
                "filetype": self.filetype.pk,
                "next": "/foo-url/",
                "attachment_file": f,
            },
            HTTP_X_REQUESTED_WITH="XMLHttpRequest",
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "ok", "redirect_url": "/foo-url/"})

    @override_settings(PAPERCLIP_TEMPLATE_PACK="bootstrap4")
    def test_add_view_ajax(self):
        perm = Permission.objects.get(codename="add_attachment")
        self.user.user_permissions.add(perm)
        self.client.login(username="foo_user", password="foo_password")

        f = SimpleUploadedFile("file.txt", b"file_content")
        response = self.client.post(
            f"/paperclip/add-for/test_app/testobject/{self.pk}/",
            {
                "embed": "File",
                "filetype": self.filetype.pk,
                "next": "/foo-url/",
                "attachment_file": f,
            },
            HTTP_X_REQUESTED_WITH="XMLHttpRequest",
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "ok", "redirect_url": "/foo-url/"})

    def test_add_view(self):
        perm = Permission.objects.get(codename="add_attachment")
        self.user.user_permissions.add(perm)
        self.client.login(username="foo_user", password="foo_password")

        f = SimpleUploadedFile("file.txt", b"file_content")
        response = self.client.post(
            f"/paperclip/add-for/test_app/testobject/{self.pk}/",
            {
                "embed": "File",
                "filetype": self.filetype.pk,
                "next": "/foo-url/",
                "attachment_file": f,
            },
        )
        self.assertRedirects(response, "/foo-url/", fetch_redirect_response=False)
        attachment = get_attachment_model().objects.first()
        regexp = f"foo_user attached paperclip/test_app_testobject/{self.pk}/file{random_suffix_regexp()}.txt"
        self.assertRegex(str(attachment), regexp)

    @override_settings(PAPERCLIP_TEMPLATE_PACK=None)
    def test_update_view(self):
        perm = Permission.objects.get(codename="change_attachment")
        self.user.user_permissions.add(perm)
        self.client.login(username="foo_user", password="foo_password")
        used_suffix = self.attachment.random_suffix
        response = self.client.post(
            f"/paperclip/update/{self.attachment.pk}/",
            {
                "embed": "File",
                "filetype": self.filetype.pk,
                "next": "/foo-url/",
                "title": "test",
            },
        )
        self.assertRedirects(response, "/foo-url/", fetch_redirect_response=False)
        attachment = get_attachment_model().objects.first()
        self.assertEqual(
            f"foo_user attached paperclip/test_app_testobject/{self.pk}/foo-title{used_suffix}.txt",
            str(attachment),
        )
        response = self.client.get(f"/paperclip/update/{self.attachment.pk}/")
        self.assertContains(response, b"Update attachment")
        self.assertContains(
            response, f'action="/paperclip/update/{self.attachment.pk}/"'
        )

    def test_update_view_deleted_file(self):
        perm = Permission.objects.get(codename="change_attachment")
        self.user.user_permissions.add(perm)
        self.client.login(username="foo_user", password="foo_password")
        file = BytesIO(b"File content")
        file.name = "foo_file.txt"
        file.seek(0)
        attachment = get_attachment_model().objects.create(
            content_object=self.object,
            filetype=self.filetype,
            attachment_file=SimpleUploadedFile(
                file.name, file.read(), content_type="text/plain"
            ),
            creator=self.user,
            author="foo author",
            title="foo title",
            legend="foo legend",
            starred=True,
        )
        response = self.client.post(
            f"/paperclip/update/{attachment.pk}/",
            {
                "embed": "File",
                "filetype": self.filetype.pk,
                "next": "/foo-url/",
                "title": "test",
            },
        )
        self.assertRedirects(response, "/foo-url/", fetch_redirect_response=False)
        attachment.refresh_from_db()
        self.assertEqual(attachment.title, "test")

    def test_delete_view(self):
        object_attachment = TestObject.objects.create(name="foo object")
        file = BytesIO(b"File content")
        file.name = "attach.txt"
        file.seek(0)
        attachment = get_attachment_model().objects.create(
            content_object=object_attachment,
            filetype=self.filetype,
            attachment_file=SimpleUploadedFile(
                file.name, file.read(), content_type="text/plain"
            ),
            creator=self.user,
            author="bar author",
            title="bar title",
            legend="bar legend",
            starred=True,
        )
        perm = Permission.objects.get(codename="delete_attachment")
        self.user.user_permissions.add(perm)
        self.client.login(username="foo_user", password="foo_password")
        self.assertEqual(get_attachment_model().objects.count(), 2)
        self.assertIn(attachment, get_attachment_model().objects.all())
        response = self.client.post(f"/paperclip/delete/{attachment.pk}/")
        self.assertRedirects(response, "/", fetch_redirect_response=False)
        self.assertEqual(get_attachment_model().objects.count(), 1)
        self.assertNotIn(attachment, get_attachment_model().objects.all())

    def test_delete_view_no_permission_delete(self):
        user_other = User.objects.create_user(
            "other_user",
            password="other_password",
            last_name="other lastname",
            first_name="other firstname",
        )
        object_attachment = TestObject.objects.create(name="foo object")
        file = BytesIO(b"File content")
        file.name = "attach.txt"
        file.seek(0)
        attachment = get_attachment_model().objects.create(
            content_object=object_attachment,
            filetype=self.filetype,
            attachment_file=SimpleUploadedFile(
                file.name, file.read(), content_type="text/plain"
            ),
            creator=user_other,
            author="bar author",
            title="bar title",
            legend="bar legend",
            starred=True,
        )
        perm = Permission.objects.get(codename="delete_attachment")
        self.user.user_permissions.add(perm)
        self.client.login(username="foo_user", password="foo_password")
        self.assertEqual(get_attachment_model().objects.count(), 2)
        self.assertIn(attachment, get_attachment_model().objects.all())
        response = self.client.post(f"/paperclip/delete/{attachment.pk}/")
        self.assertRedirects(response, "/", fetch_redirect_response=False)

        messages = list(get_messages(response.wsgi_request))
        self.assertEqual(
            str(messages[0]), "You are not allowed to delete this attachment."
        )
        self.assertEqual(get_attachment_model().objects.count(), 2)
        self.assertIn(attachment, get_attachment_model().objects.all())

    def test_star_view(self):
        object_attachment = TestObject.objects.create(name="foo object")
        file = BytesIO(b"File content")
        file.name = "attach.txt"
        file.seek(0)
        attachment = get_attachment_model().objects.create(
            content_object=object_attachment,
            filetype=self.filetype,
            attachment_file=SimpleUploadedFile(
                file.name, file.read(), content_type="text/plain"
            ),
            creator=self.user,
            author="bar author",
            title="bar title",
            legend="bar legend",
        )
        perm = Permission.objects.get(codename="change_attachment")
        self.user.user_permissions.add(perm)
        self.client.login(username="foo_user", password="foo_password")
        self.assertFalse(attachment.starred)
        response = self.client.post(f"/paperclip/star/{attachment.pk}/")
        self.assertEqual(response.json(), {"status": "ok", "starred": True})
        attachment.refresh_from_db()
        self.assertTrue(attachment.starred)
        response = self.client.get(
            f"/paperclip/star/{attachment.pk}/", {"unstar": True}
        )
        self.assertEqual(response.json(), {"status": "ok", "starred": False})
        attachment.refresh_from_db()
        self.assertFalse(attachment.starred)

    def test_get_view(self):
        perm = Permission.objects.get(codename="read_attachment")
        self.user.user_permissions.add(perm)
        self.client.login(username="foo_user", password="foo_password")
        response = self.client.get(
            f"/paperclip/get/test_app/testobject/{self.pk}/", safe=False
        )
        self.assertEqual(response.json()[0]["id"], 1)
        self.assertEqual(response.json()[0]["title"], "foo title")
        self.assertEqual(response.json()[0]["legend"], "foo legend")
        regexp = f"/paperclip/test_app_testobject/{self.pk}/foo-title{random_suffix_regexp()}.txt"
        self.assertRegex(response.json()[0]["url"], regexp)
        self.assertEqual(response.json()[0]["type"], "foo filetype")
        self.assertEqual(response.json()[0]["author"], "foo author")
        regexp = f"foo-title{random_suffix_regexp()}.txt"
        self.assertRegex(response.json()[0]["filename"], regexp)
        self.assertEqual(response.json()[0]["mimetype"], ["text", "plain"])
        self.assertEqual(response.json()[0]["is_image"], False)
        self.assertEqual(response.json()[0]["starred"], True)

    def test_add_view_with_invalid_file(self):
        perm = Permission.objects.get(codename="add_attachment")
        self.user.user_permissions.add(perm)
        self.client.login(username="foo_user", password="foo_password")

        f = SimpleUploadedFile("file.extension", b"file_content")
        response = self.client.post(
            f"/paperclip/add-with-redirect/test_app/testobject/{self.pk}/",
            {
                "embed": "File",
                "filetype": self.filetype.pk,
                "next": "/foo-url/",
                "attachment_file": f,
            },
        )
        messages = list(get_messages(response.wsgi_request))
        self.assertEqual(
            "File type “extension” is not allowed. Allowed types are: ['jpg', 'jpeg', 'png', 'pdf', 'txt', 'plain'].\n",
            str(messages[0]),
        )
        self.assertRedirects(response, "/foo-url/", fetch_redirect_response=False)

    def test_add_view_with_invalid_file_ajax_redirect_on_error(self):
        perm = Permission.objects.get(codename="add_attachment")
        self.user.user_permissions.add(perm)
        self.client.login(username="foo_user", password="foo_password")

        f = SimpleUploadedFile("file.extension", b"file_content")
        response = self.client.post(
            f"/paperclip/add-with-redirect/test_app/testobject/{self.pk}/",
            {
                "embed": "File",
                "filetype": self.filetype.pk,
                "next": "/foo-url/",
                "attachment_file": f,
            },
            HTTP_X_REQUESTED_WITH="XMLHttpRequest",
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json(), {"status": "error", "redirect_url": "/foo-url/"}
        )

    def test_add_view_with_youtube_embed_clears_attachment_file(self):
        perm = Permission.objects.get(codename="add_attachment")
        self.user.user_permissions.add(perm)
        self.client.login(username="foo_user", password="foo_password")

        response = self.client.post(
            f"/paperclip/add-for/test_app/testobject/{self.pk}/",
            {
                "embed": "Youtube",
                "attachment_video": "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
                "filetype": self.filetype.pk,
                "next": "/foo-url/",
            },
        )
        self.assertRedirects(response, "/foo-url/", fetch_redirect_response=False)
        attachment = get_attachment_model().objects.first()
        self.assertEqual(
            attachment.attachment_video, "https://www.youtube.com/watch?v=dQw4w9WgXcQ"
        )
        self.assertFalse(attachment.attachment_file)

    def test_clean_attachment_file_handles_missing_file_on_update(self):
        attachment = get_attachment_model().objects.create(
            content_object=self.object,
            filetype=self.filetype,
            attachment_file=SimpleUploadedFile(
                "missing.txt", b"content", content_type="text/plain"
            ),
            creator=self.user,
            title="missing title",
        )
        os.remove(attachment.attachment_file.path)
        request = RequestFactory().post(f"/paperclip/update/{attachment.pk}/")
        request.user = self.user
        form = paperclip.forms.AttachmentForm(
            request, instance=attachment, object=self.object
        )
        form.cleaned_data = {"attachment_file": attachment.attachment_file}
        self.assertEqual(form.clean_attachment_file(), attachment.attachment_file)

    def test_update_view_passes_extra_context(self):
        perm = Permission.objects.get(codename="change_attachment")
        self.user.user_permissions.add(perm)
        request = RequestFactory().get(f"/paperclip/update/{self.attachment.pk}/")
        request.user = self.user
        response = update_attachment(
            request,
            self.attachment.pk,
            extra_context={"attachment_form_next": "/extra-next/"},
        )
        self.assertEqual(response.status_code, 200)

    def test_get_view_unknown_content_type_returns_404(self):
        perm = Permission.objects.get(codename="read_attachment")
        self.user.user_permissions.add(perm)
        self.client.login(username="foo_user", password="foo_password")
        response = self.client.get("/paperclip/get/unknown_app/unknown_model/1/")
        self.assertEqual(response.status_code, 404)


@override_settings(MEDIA_ROOT=TemporaryDirectory().name)
class TestResizeAttachmentsOnUpload(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(
            "foo_user",
            password="foo_password",
            last_name="foo lastname",
            first_name="foo firstname",
        )
        cls.object = TestObject.objects.create(name="foo object")
        cls.filetype = get_filetype_model().objects.create(type="foo filetype")

    def get_big_dummy_uploaded_image(self):
        file = BytesIO()
        image = Image.new("RGBA", size=(2000, 4000), color=(155, 0, 0))
        image.save(file, "png")
        file.name = "test_big.png"
        file.seek(0)
        return SimpleUploadedFile(file.name, file.read(), content_type="image/png")

    def get_small_dummy_uploaded_image(self):
        file = BytesIO()
        image = Image.new("RGB", size=(20, 40), color=(155, 0, 0))
        image.save(file, "jpeg")
        file.name = "small.jpg"
        file.seek(0)
        return SimpleUploadedFile(file.name, file.read(), content_type="image/png")

    @patch("paperclip.models.PAPERCLIP_RESIZE_ATTACHMENTS_ON_UPLOAD", True)
    def test_attachment_is_resized(self):
        attachment = get_attachment_model().objects.create(
            content_object=self.object,
            filetype=self.filetype,
            attachment_file=self.get_big_dummy_uploaded_image(),
            creator=self.user,
            author="foo author",
            title="foo title",
            legend="foo legend",
            starred=True,
        )
        self.assertEqual((640, 1280), get_image_dimensions(attachment.attachment_file))

    def test_attachment_is_not_resized_by_default(self):
        attachment = get_attachment_model().objects.create(
            content_object=self.object,
            filetype=self.filetype,
            attachment_file=self.get_big_dummy_uploaded_image(),
            creator=self.user,
            author="foo author",
            title="foo title",
            legend="foo legend",
            starred=True,
        )
        self.assertEqual((2000, 4000), get_image_dimensions(attachment.attachment_file))

    @patch("paperclip.models.PAPERCLIP_RESIZE_ATTACHMENTS_ON_UPLOAD", True)
    @patch("paperclip.models.PAPERCLIP_MAX_ATTACHMENT_WIDTH", 2100)
    @patch("paperclip.models.PAPERCLIP_MAX_ATTACHMENT_HEIGHT", 100)
    def test_attachment_is_resized_per_height(self):
        attachment = get_attachment_model().objects.create(
            content_object=self.object,
            filetype=self.filetype,
            attachment_file=self.get_big_dummy_uploaded_image(),
            creator=self.user,
            author="foo author",
            title="foo title",
            legend="foo legend",
            starred=True,
        )
        attachment.refresh_from_db()
        self.assertEqual((50, 100), get_image_dimensions(attachment.attachment_file))

    @patch("paperclip.models.PAPERCLIP_RESIZE_ATTACHMENTS_ON_UPLOAD", True)
    @patch("paperclip.models.PAPERCLIP_MAX_ATTACHMENT_WIDTH", 100)
    @patch("paperclip.models.PAPERCLIP_MAX_ATTACHMENT_HEIGHT", 2100)
    def test_attachment_is_resized_per_width(self):
        attachment = get_attachment_model().objects.create(
            content_object=self.object,
            filetype=self.filetype,
            attachment_file=self.get_big_dummy_uploaded_image(),
            creator=self.user,
            author="foo author",
            title="foo title",
            legend="foo legend",
            starred=True,
        )
        self.assertEqual((100, 200), get_image_dimensions(attachment.attachment_file))

    @patch("paperclip.models.PAPERCLIP_RESIZE_ATTACHMENTS_ON_UPLOAD", True)
    @patch("paperclip.models.PAPERCLIP_RESIZE_ATTACHMENTS_ON_UPLOAD", True)
    @patch("paperclip.models.PAPERCLIP_MAX_ATTACHMENT_WIDTH", 100)
    @patch("paperclip.models.PAPERCLIP_MAX_ATTACHMENT_HEIGHT", 2100)
    def test_attachment_is_resized_when_updated(self):
        # Create attachment with small image
        small_image = self.get_small_dummy_uploaded_image()
        attachment = get_attachment_model().objects.create(
            content_object=self.object,
            filetype=self.filetype,
            attachment_file=small_image,
            creator=self.user,
            author="foo author",
            title="foo title",
            legend="foo legend",
            starred=True,
        )
        self.assertEqual((20, 40), get_image_dimensions(attachment.attachment_file))
        # Update attachment with big image and assert picture resized
        permission = Permission.objects.get(codename="change_attachment")
        self.user.user_permissions.add(permission)
        self.client.force_login(self.user)
        big_image = self.get_big_dummy_uploaded_image()
        response = self.client.post(
            reverse("update_attachment", kwargs={"attachment_pk": attachment.pk}),
            data={
                "attachment_file": big_image,
                "filetype": self.filetype.pk,
                "author": "newauthor",
                "next": f"/test_object/{self.object.pk}",
                "embed": "File",
            },
        )
        self.assertEqual(response.status_code, 302)
        # Refresh object
        attachment = get_attachment_model().objects.get(pk=attachment.pk)
        old_name = attachment.attachment_file.name
        self.assertEqual(attachment.author, "newauthor")
        self.assertEqual((100, 200), get_image_dimensions(attachment.attachment_file))
        response = self.client.post(
            reverse("update_attachment", kwargs={"attachment_pk": attachment.pk}),
            data={
                "filetype": self.filetype.pk,
                "author": "newauthor",
                "next": f"/test_object/{self.object.pk}",
                "embed": "File",
            },
        )
        self.assertEqual(response.status_code, 302)
        # Refresh object
        attachment = get_attachment_model().objects.get(pk=attachment.pk)
        old_name, ext = os.path.splitext(old_name)
        regexp = f"{old_name}(_[a-zA-Z0-9]{{7}})?{ext}"
        self.assertRegex(attachment.attachment_file.name, regexp)
        big_image = self.get_big_dummy_uploaded_image()
        response = self.client.post(
            reverse("update_attachment", kwargs={"attachment_pk": attachment.pk}),
            data={
                "attachment_file": big_image,
                "filetype": self.filetype.pk,
                "author": "newauthor",
                "next": f"/test_object/{self.object.pk}",
                "embed": "File",
            },
        )
        self.assertEqual(response.status_code, 302)
        # Refresh object
        attachment = get_attachment_model().objects.get(pk=attachment.pk)
        self.assertNotEqual(attachment.attachment_file.name, old_name)

    @patch("paperclip.forms.settings.PAPERCLIP_MAX_BYTES_SIZE_IMAGE", 1093)
    def test_attachment_is_larger_max_size(self):
        # Create attachment with small image
        permission = Permission.objects.get(codename="add_attachment")
        self.user.user_permissions.add(permission)
        self.client.force_login(self.user)

        file = BytesIO()
        image = Image.new("RGBA", size=(200, 400), color=(155, 0, 0))
        image.save(file, "png")
        file.name = "small.png"
        file.seek(0)
        response = self.client.post(
            reverse(
                "add_attachment",
                kwargs={
                    "app_label": self.object._meta.app_label,
                    "model_name": self.object._meta.model_name,
                    "pk": self.object.pk,
                },
            ),
            data={
                "creator": self.user,
                "attachment_file": SimpleUploadedFile(
                    file.name, file.read(), content_type="image/png"
                ),
                "filetype": self.filetype.pk,
                "author": "newauthor",
                "embed": "File",
                "next": f"/test_object/{self.object.pk}",
            },
        )
        self.assertEqual(response.status_code, 302)
        self.assertEqual(get_attachment_model().objects.count(), 1)

        big_image = self.get_big_dummy_uploaded_image()
        response = self.client.post(
            reverse(
                "add_attachment",
                kwargs={
                    "app_label": self.object._meta.app_label,
                    "model_name": self.object._meta.model_name,
                    "pk": self.object.pk,
                },
            ),
            data={
                "creator": self.user,
                "attachment_file": big_image,
                "filetype": self.filetype.pk,
                "author": "newauthor",
                "embed": "File",
                "next": f"/test_object/{self.object.pk}",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(get_attachment_model().objects.count(), 1)
        self.assertIn(b"The uploaded file is too large", response.content)

    @patch("paperclip.forms.settings.PAPERCLIP_MIN_IMAGE_UPLOAD_WIDTH", 50)
    def test_attachment_is_not_wide_enough(self):
        # Create attachment with small image
        permission = Permission.objects.get(codename="add_attachment")
        self.user.user_permissions.add(permission)
        self.client.force_login(self.user)

        file = BytesIO()
        image = Image.new("RGBA", size=(51, 400), color=(155, 0, 0))
        image.save(file, "png")
        file.name = "big.png"
        file.seek(0)
        response = self.client.post(
            reverse(
                "add_attachment",
                kwargs={
                    "app_label": self.object._meta.app_label,
                    "model_name": self.object._meta.model_name,
                    "pk": self.object.pk,
                },
            ),
            data={
                "creator": self.user,
                "attachment_file": SimpleUploadedFile(
                    file.name, file.read(), content_type="image/png"
                ),
                "filetype": self.filetype.pk,
                "author": "newauthor",
                "embed": "File",
                "next": f"/test_object/{self.object.pk}",
            },
        )
        self.assertEqual(response.status_code, 302)
        self.assertEqual(get_attachment_model().objects.count(), 1)

        small_file = BytesIO()
        small_image = Image.new("RGBA", size=(49, 400), color=(155, 0, 0))
        small_image.save(small_file, "png")
        small_file.name = "small.png"
        small_file.seek(0)
        response = self.client.post(
            reverse(
                "add_attachment",
                kwargs={
                    "app_label": self.object._meta.app_label,
                    "model_name": self.object._meta.model_name,
                    "pk": self.object.pk,
                },
            ),
            data={
                "creator": self.user,
                "attachment_file": SimpleUploadedFile(
                    small_file.name, small_file.read(), content_type="image/png"
                ),
                "filetype": self.filetype.pk,
                "author": "newauthor",
                "embed": "File",
                "next": f"/test_object/{self.object.pk}",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(get_attachment_model().objects.count(), 1)
        self.assertIn(b"The uploaded file is not wide enough", response.content)

    @patch("paperclip.forms.settings.PAPERCLIP_MIN_IMAGE_UPLOAD_HEIGHT", 50)
    def test_attachment_is_not_tall_enough(self):
        # Create attachment with small image
        permission = Permission.objects.get(codename="add_attachment")
        self.user.user_permissions.add(permission)
        self.client.force_login(self.user)

        file = BytesIO()
        image = Image.new("RGBA", size=(400, 51), color=(155, 0, 0))
        image.save(file, "png")
        file.name = "big.png"
        file.seek(0)
        response = self.client.post(
            reverse(
                "add_attachment",
                kwargs={
                    "app_label": self.object._meta.app_label,
                    "model_name": self.object._meta.model_name,
                    "pk": self.object.pk,
                },
            ),
            data={
                "creator": self.user,
                "attachment_file": SimpleUploadedFile(
                    file.name, file.read(), content_type="image/png"
                ),
                "filetype": self.filetype.pk,
                "author": "newauthor",
                "embed": "File",
                "next": f"/test_object/{self.object.pk}",
            },
        )
        self.assertEqual(response.status_code, 302)
        self.assertEqual(get_attachment_model().objects.count(), 1)

        small_file = BytesIO()
        small_image = Image.new("RGBA", size=(400, 49), color=(155, 0, 0))
        small_image.save(small_file, "png")
        small_file.name = "small.png"
        small_file.seek(0)
        response = self.client.post(
            reverse(
                "add_attachment",
                kwargs={
                    "app_label": self.object._meta.app_label,
                    "model_name": self.object._meta.model_name,
                    "pk": self.object.pk,
                },
            ),
            data={
                "creator": self.user,
                "attachment_file": SimpleUploadedFile(
                    small_file.name, small_file.read(), content_type="image/png"
                ),
                "filetype": self.filetype.pk,
                "author": "newauthor",
                "embed": "File",
                "next": f"/test_object/{self.object.pk}",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(get_attachment_model().objects.count(), 1)
        self.assertIn(b"The uploaded file is not tall enough", response.content)


class LicenseModelTestCase(TestCase):
    def test_str(self):
        self.assertEqual(str(License.objects.create(label="foo")), "foo")


class FileSuffixTestCase(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(
            "foo_user",
            password="foo_password",
            last_name="foo lastname",
            first_name="foo firstname",
        )
        cls.object = TestObject.objects.create(name="foo object")
        cls.filetype = get_filetype_model().objects.create(type="foo filetype")

    def test_filename_generation(self):
        # Prepare attachment
        file = BytesIO(b"File content")
        file.name = "foo_file.txt"
        file.seek(0)
        attachment = get_attachment_model().objects.create(
            content_object=self.object,
            filetype=self.filetype,
            creator=self.user,
            author="foo author",
            legend="foo legend",
            starred=True,
        )
        # Assert filename and suffix are not computed if there is no file in attachment
        self.assertIsNone(attachment.prepare_file_suffix())
        # Assert filename is made of attachment file name plus random suffix
        attachment.attachment_file = SimpleUploadedFile(
            file.name, file.read(), content_type="text/plain"
        )
        name_1 = attachment.prepare_file_suffix()
        regexp = random_suffix_regexp()
        self.assertRegex(attachment.random_suffix, regexp)
        new_name = f"foo_file{attachment.random_suffix}.txt"
        self.assertEqual(name_1, new_name)
        # Assert filename is made of attachment title plus random suffix
        attachment.random_suffix = None
        attachment.title = "foo_title"
        name_2 = attachment.prepare_file_suffix()
        self.assertRegex(attachment.random_suffix, regexp)
        new_name = f"foo_title{attachment.random_suffix}.txt"
        self.assertEqual(name_2, new_name)
        # Assert filename is made of basename argument plus random suffix
        attachment.random_suffix = None
        name_3 = attachment.prepare_file_suffix("basename.txt")
        self.assertRegex(attachment.random_suffix, regexp)
        new_name = f"basename{attachment.random_suffix}.txt"
        self.assertEqual(name_3, new_name)


class AttachmentFormConfigTestCase(TestCase):
    def test_form_fields_depend_on_video_and_link_settings(self):
        from django.db import models

        class AttachmentWithLink(get_attachment_model()):
            attachment_link = models.URLField(blank=True, default="")

            class Meta:
                abstract = True

        try:
            with (
                patch.object(
                    paperclip.settings,
                    "get_attachment_model",
                    return_value=AttachmentWithLink,
                ),
                patch.object(paperclip.settings, "PAPERCLIP_ENABLE_VIDEO", True),
                patch.object(paperclip.settings, "PAPERCLIP_ENABLE_LINK", True),
            ):
                importlib.reload(paperclip.forms)
                self.assertIn("embed", paperclip.forms.AttachmentForm.Meta.fields)
                self.assertIn(
                    "attachment_video", paperclip.forms.AttachmentForm.Meta.fields
                )
                self.assertIn(
                    "attachment_link", paperclip.forms.AttachmentForm.Meta.fields
                )

            with (
                patch.object(
                    paperclip.settings,
                    "get_attachment_model",
                    return_value=AttachmentWithLink,
                ),
                patch.object(paperclip.settings, "PAPERCLIP_ENABLE_VIDEO", False),
                patch.object(paperclip.settings, "PAPERCLIP_ENABLE_LINK", True),
            ):
                importlib.reload(paperclip.forms)
                self.assertIn("embed", paperclip.forms.AttachmentForm.Meta.fields)
                self.assertNotIn(
                    "attachment_video", paperclip.forms.AttachmentForm.Meta.fields
                )
                self.assertIn(
                    "attachment_link", paperclip.forms.AttachmentForm.Meta.fields
                )

            with (
                patch.object(paperclip.settings, "PAPERCLIP_ENABLE_VIDEO", False),
                patch.object(paperclip.settings, "PAPERCLIP_ENABLE_LINK", False),
            ):
                importlib.reload(paperclip.forms)
                self.assertNotIn("embed", paperclip.forms.AttachmentForm.Meta.fields)
                self.assertNotIn(
                    "attachment_video", paperclip.forms.AttachmentForm.Meta.fields
                )
                self.assertNotIn(
                    "attachment_link", paperclip.forms.AttachmentForm.Meta.fields
                )
        finally:
            importlib.reload(paperclip.forms)


class AttachmentModelLinkFieldTestCase(TestCase):
    def test_attachment_defines_link_field_when_enabled(self):
        original_attachment = paperclip.models.Attachment
        try:
            with patch.object(paperclip.settings, "PAPERCLIP_ENABLE_LINK", True):
                importlib.reload(paperclip.models)
                field_names = [
                    f.name for f in paperclip.models.Attachment._meta.get_fields()
                ]
                self.assertIn("attachment_link", field_names)
        finally:
            importlib.reload(paperclip.models)
            paperclip.models.Attachment = original_attachment


class SettingsTestCase(TestCase):
    def test_get_template_pack_uses_module_level_default_when_setting_absent(self):
        with patch.object(paperclip.settings, "PAPERCLIP_TEMPLATE_PACK", "custom"):
            self.assertEqual(paperclip.settings.get_template_pack(), "custom")

    def test_get_template_pack_sets_crispy_defaults_when_absent(self):
        for pack in ("bootstrap4", "bootstrap5"):
            with self.subTest(pack=pack):
                fake_settings = SimpleNamespace(
                    PAPERCLIP_TEMPLATE_PACK=pack,
                    is_overridden=lambda name: False,
                )
                previous_flag = paperclip.settings._AUTO_SET_CRISPY_TEMPLATE_PACK
                try:
                    with patch.object(paperclip.settings, "settings", fake_settings):
                        self.assertEqual(paperclip.settings.get_template_pack(), pack)
                        self.assertEqual(
                            fake_settings.CRISPY_ALLOWED_TEMPLATE_PACKS, (pack,)
                        )
                        self.assertEqual(fake_settings.CRISPY_TEMPLATE_PACK, pack)
                        delattr(fake_settings, "PAPERCLIP_TEMPLATE_PACK")
                        self.assertIsNone(paperclip.settings.get_template_pack())
                finally:
                    paperclip.settings._AUTO_SET_CRISPY_TEMPLATE_PACK = previous_flag


@override_settings(MEDIA_ROOT=TemporaryDirectory().name)
class TemplateTagsTestCase(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user("tag_user", password="password")
        cls.object = TestObject.objects.create(name="tag object")
        cls.filetype_photo = get_filetype_model().objects.create(type="Photo")
        cls.filetype_doc = get_filetype_model().objects.create(type="Document")
        cls.att_photo = get_attachment_model().objects.create(
            content_object=cls.object,
            filetype=cls.filetype_photo,
            attachment_file=SimpleUploadedFile(
                "a.txt", b"photo", content_type="text/plain"
            ),
            creator=cls.user,
            title="Photo item",
        )
        cls.att_doc = get_attachment_model().objects.create(
            content_object=cls.object,
            filetype=cls.filetype_doc,
            attachment_file=SimpleUploadedFile(
                "b.txt", b"doc", content_type="text/plain"
            ),
            creator=cls.user,
            title="Doc item",
        )

    def test_delete_attachment_others_filter(self):
        self.assertFalse(delete_attachment_others([]))
        self.assertTrue(delete_attachment_others(["test_app.delete_attachment_others"]))

    def test_icon_name_filter_for_known_and_unknown_mimetypes(self):
        self.assertEqual(icon_name(SimpleNamespace(mimetype=None)), "bin")
        self.assertEqual(
            icon_name(SimpleNamespace(mimetype=("application", "octet-stream"))), "bin"
        )
        self.assertEqual(icon_name(SimpleNamespace(mimetype="application/pdf")), "pdf")

    def test_get_attachments_for_filtered_by_filetype(self):
        tpl = Template(
            "{% load attachments_tags %}"
            '{% get_attachments_for obj as "filtered" only_type ft %}'
            "{% for a in filtered %}{{ a.title }}{% endfor %}"
        )
        rendered = tpl.render(Context({"obj": self.object, "ft": self.filetype_photo}))
        self.assertEqual(rendered, "Photo item")


class UtilsAndValidatorsTestCase(TestCase):
    def test_mimetype_and_is_an_image_for_empty_values(self):
        self.assertIsNone(mimetype(None))
        self.assertIsNone(mimetype(""))
        self.assertFalse(is_an_image(None))
        self.assertTrue(is_an_image("image/png"))
        self.assertFalse(is_an_image("text/plain"))

    def test_mimetype_returns_none_when_file_missing_on_disk(self):
        class MissingFile:
            @property
            def file(self):
                raise FileNotFoundError

        self.assertIsNone(mimetype(MissingFile()))

    def test_file_validator_equality(self):
        v1 = FileValidator()
        v1.message = "error"
        v2 = FileValidator()
        v2.message = "error"
        v3 = FileValidator()
        v3.message = "other"
        self.assertEqual(v1, v2)
        self.assertNotEqual(v1, v3)
        self.assertNotEqual(v1, object())

    def test_file_mimetype_validator_rejects_mismatched_content(self):
        validator = FileMimetypeValidator()
        fake_jpg = SimpleUploadedFile(
            "fake.jpg", b"plain text content", content_type="image/jpeg"
        )
        with self.assertRaises(ValidationError) as ctx:
            validator(fake_jpg)
        self.assertIn("not allowed for", str(ctx.exception))


class CleanAttachmentsCommandTestCase(TestCase):
    def test_path_cmp_orders_children_before_parent_and_alphabetically(self):
        self.assertEqual(path_cmp("/a/", "/a/file.txt"), 1)
        self.assertEqual(path_cmp("/a/file.txt", "/a/"), -1)
        self.assertEqual(path_cmp("/a/b", "/a/c"), -1)
        self.assertEqual(path_cmp("/a/c", "/a/b"), 1)

    def test_clean_attachments_reports_when_no_obsolete_files(self):
        with TemporaryDirectory() as tmpdir, override_settings(MEDIA_ROOT=tmpdir):
            out = StringIO()
            call_command("clean_attachments", "--noinput", stdout=out)
            self.assertIn(
                "No obsolete attached file to remove from disk.", out.getvalue()
            )

    def test_clean_attachments_removes_obsolete_files_and_dirs_non_interactive(self):
        with TemporaryDirectory() as tmpdir, override_settings(MEDIA_ROOT=tmpdir):
            user = User.objects.create_user("clean_user", password="password")
            obj = TestObject.objects.create(name="clean object")
            ft = get_filetype_model().objects.create(type="CleanType")
            att = get_attachment_model().objects.create(
                content_object=obj,
                filetype=ft,
                attachment_file=SimpleUploadedFile(
                    "kept.txt", b"kept", content_type="text/plain"
                ),
                creator=user,
            )
            obsolete_dir = os.path.join(tmpdir, "paperclip", "obsolete_dir")
            os.makedirs(obsolete_dir)
            obsolete_file = os.path.join(obsolete_dir, "orphan.txt")
            with open(obsolete_file, "wb") as fh:
                fh.write(b"orphan")

            out = StringIO()
            call_command("clean_attachments", "--noinput", stdout=out)

            self.assertTrue(os.path.exists(att.attachment_file.path))
            self.assertFalse(os.path.exists(obsolete_file))
            self.assertFalse(os.path.exists(obsolete_dir))
            self.assertIn(
                "2 obsolete attached files removed from disk.", out.getvalue()
            )

    def test_clean_attachments_interactive_confirms_deletion(self):
        with TemporaryDirectory() as tmpdir, override_settings(MEDIA_ROOT=tmpdir):
            paperclip_dir = os.path.join(tmpdir, "paperclip")
            os.makedirs(paperclip_dir)
            obsolete_file = os.path.join(paperclip_dir, "orphan.txt")
            with open(obsolete_file, "wb") as fh:
                fh.write(b"orphan")

            out = StringIO()
            with patch("builtins.input", return_value="yes"):
                call_command("clean_attachments", stdout=out)

            self.assertFalse(os.path.exists(obsolete_file))
            self.assertIn("1 obsolete attached file removed from disk.", out.getvalue())

    def test_clean_attachments_interactive_cancels_on_no(self):
        with TemporaryDirectory() as tmpdir, override_settings(MEDIA_ROOT=tmpdir):
            paperclip_dir = os.path.join(tmpdir, "paperclip")
            os.makedirs(paperclip_dir)
            obsolete_file = os.path.join(paperclip_dir, "orphan.txt")
            with open(obsolete_file, "wb") as fh:
                fh.write(b"orphan")

            out = StringIO()
            with (
                patch("builtins.input", return_value="no"),
                self.assertRaises(CommandError),
            ):
                call_command("clean_attachments", stdout=out)

            self.assertTrue(os.path.exists(obsolete_file))
