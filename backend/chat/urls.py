from django.urls import path

from .views import ask, ask_stream, health

urlpatterns = [
    path("ask/", ask, name="ask"),
    path("ask/stream/", ask_stream, name="ask-stream"),
    path("health/", health, name="health"),
]
