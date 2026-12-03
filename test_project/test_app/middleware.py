from django.test.utils import override_settings


class TemplatePackDemoMiddleware:
    """Disable the bootstrap4 template pack for the demo /normal/ route and its AJAX calls."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        referer = request.META.get("HTTP_REFERER", "")
        if request.path.endswith("/normal/") or "/normal/" in referer:
            with override_settings(PAPERCLIP_TEMPLATE_PACK=None):
                return self.get_response(request)
        return self.get_response(request)
