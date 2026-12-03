from django.test.utils import override_settings


class TemplatePackDemoMiddleware:
    """Switch PAPERCLIP_TEMPLATE_PACK for demo routes (/normal/, /bootstrap4/, /bootstrap5/) and their AJAX calls."""

    ROUTES = (
        ("/normal/", None),
        ("/bootstrap4/", "bootstrap4"),
        ("/bootstrap5/", "bootstrap5"),
    )

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        for suffix, pack in self.ROUTES:
            if request.path.endswith(suffix):
                with override_settings(PAPERCLIP_TEMPLATE_PACK=pack):
                    return self.get_response(request)

        referer = request.META.get("HTTP_REFERER", "")
        for suffix, pack in self.ROUTES:
            if suffix in referer:
                with override_settings(PAPERCLIP_TEMPLATE_PACK=pack):
                    return self.get_response(request)

        return self.get_response(request)
