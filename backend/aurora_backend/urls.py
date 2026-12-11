from django.urls import include, path, re_path
from django.views.generic import TemplateView

urlpatterns = [
    path("api/", include("chat.urls")),
    # Single-page app: everything else gets the built index.html.
    re_path(r"^(?!api/|static/|assets/).*$", TemplateView.as_view(template_name="index.html")),
]
