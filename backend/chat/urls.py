from django.urls import path

from .insights import insights
from .share_views import create_share, get_share
from .views import ask, ask_stream, health

urlpatterns = [
    path("ask/", ask, name="ask"),
    path("ask/stream/", ask_stream, name="ask-stream"),
    path("health/", health, name="health"),
    path("insights/", insights, name="insights"),
    path("share/", create_share, name="share-create"),
    path("share/<str:share_id>/", get_share, name="share-detail"),
]
