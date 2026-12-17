from django.conf import settings
from django.http import HttpResponse


class FrontendCorsMiddleware:
    """Allow the configured static frontend origin to call Django APIs."""
    def __init__(self, get_response):
        self.get_response = get_response
        configured = getattr(settings, "FRONTEND_ORIGINS", "")
        self.origins = {item.strip().rstrip("/") for item in configured.split(",") if item.strip()}
        self.origins.update({"http://localhost:3000", "http://127.0.0.1:3000"})

    def __call__(self, request):
        origin = request.headers.get("Origin", "").rstrip("/")
        if request.method == "OPTIONS" and origin in self.origins:
            response = HttpResponse(status=204)
        else:
            response = self.get_response(request)
        if origin in self.origins:
            response["Access-Control-Allow-Origin"] = origin
            response["Access-Control-Allow-Credentials"] = "true"
            response["Access-Control-Allow-Headers"] = "Content-Type, Authorization"
            response["Access-Control-Allow-Methods"] = "GET, POST, PATCH, DELETE, OPTIONS"
            response["Vary"] = "Origin"
        return response
