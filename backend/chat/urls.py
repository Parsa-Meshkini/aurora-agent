from django.urls import path

from .views import ask, health

urlpatterns = [
    path("ask/", ask, name="ask"),
    path("health/", health, name="health"),
]
