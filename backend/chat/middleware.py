from django.conf import settings

BASE_POLICY = [
    "default-src 'self'",
    "script-src 'self'",
    "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com",
    "font-src 'self' https://fonts.gstatic.com",
    "img-src 'self' data:",
    "connect-src 'self'",
    "object-src 'none'",
    "base-uri 'self'",
    "form-action 'self'",
]
CONTENT_SECURITY_POLICY = "; ".join([*BASE_POLICY, "frame-ancestors 'none'"])


def embeddable_policy(origins):
    """CSP for the chat page when the widget may frame it from these origins."""
    return "; ".join([*BASE_POLICY, f"frame-ancestors 'self' {' '.join(origins)}"])


# Microphone is allowed for this origin only: voice questions (Web Speech API).
PERMISSIONS_POLICY = "camera=(), microphone=(self), geolocation=(), payment=(), usb=()"


class SecurityHeadersMiddleware:
    """Headers Django's SecurityMiddleware doesn't set."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        origins = settings.EMBED_ALLOWED_ORIGINS
        if request.path == "/" and origins:
            # Only the chat page can be framed, and only by the sites running the
            # embed widget; every other page and the API stay unframeable.
            response.setdefault("Content-Security-Policy", embeddable_policy(origins))
            del response["X-Frame-Options"]
        response.setdefault("Content-Security-Policy", CONTENT_SECURITY_POLICY)
        response.setdefault("Permissions-Policy", PERMISSIONS_POLICY)
        if request.path.startswith("/api/"):
            response.setdefault("Cache-Control", "no-store")
        # Shared chats and the insights page aren't for search engines.
        if request.path.startswith(("/s/", "/api/share/", "/insights", "/api/insights/")):
            response.setdefault("X-Robots-Tag", "noindex, nofollow")
        return response
