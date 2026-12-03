import os
from io import BytesIO
from tempfile import TemporaryDirectory
from unittest.mock import patch

from django.contrib.auth.models import Permission, User
from django.contrib.messages import get_messages
from django.core.files.images import get_image_dimensions
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from PIL import Image

from paperclip.models import random_suffix_regexp
from paperclip.settings import get_attachment_model, get_filetype_model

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
        self.assertContains(response_update, "btn-secondary")

    @override_settings(CRISPY_TEMPLATE_PACK="bootstrap4")
    def test_detail_view_uses_crispy_bootstrap4_fallback(self):
        perm_read = Permission.objects.get(codename="read_attachment")
        self.user.user_permissions.add(perm_read)
        self.client.login(username="foo_user", password="foo_password")
        response = self.client.get(f"/test_object/{self.pk}/")
        self.assertTemplateUsed(response, "paperclip/bootstrap4/attachment_list.html")
        self.assertTemplateUsed(response, "paperclip/bootstrap4/_attachment_table.html")

    @override_settings(
        CRISPY_TEMPLATE_PACK="bootstrap4", PAPERCLIP_TEMPLATE_PACK=None
    )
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
        self.assertEqual(
            response.json(), {"status": "ok", "redirect_url": "/foo-url/"}
        )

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
