from django.test.utils import override_settings


class Bootstrap4DemoMiddleware:
    """Enable the bootstrap4 template pack for the demo /bootstrap4/ route and its AJAX calls."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        referer = request.META.get("HTTP_REFERER", "")
        if request.path.endswith("/bootstrap4/") or "/bootstrap4/" in referer:
            with override_settings(PAPERCLIP_TEMPLATE_PACK="bootstrap4"):
                return self.get_response(request)
        return self.get_response(request)
