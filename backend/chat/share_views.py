"""Publish a conversation at /s/<id> and read it back."""

from django.conf import settings
from django.shortcuts import get_object_or_404
from rest_framework import serializers, status
from rest_framework.decorators import api_view, throttle_classes
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle

from . import sharing
from .models import SharedChat
from .tools import load_projects
from .views import MAX_JOB_DESCRIPTION_CHARS

MAX_SHARED_TURNS = 20


class ShareThrottle(AnonRateThrottle):
    scope = "chat_share"


class SourceSerializer(serializers.Serializer):
    id = serializers.IntegerField(min_value=1, max_value=20)
    title = serializers.CharField(max_length=200)
    url = serializers.URLField(max_length=500, allow_blank=True)


class SharedTurnSerializer(serializers.Serializer):
    question = serializers.CharField(max_length=MAX_JOB_DESCRIPTION_CHARS)
    kind = serializers.ChoiceField(choices=["text", "job"], default="text")
    reply = serializers.CharField(max_length=20000, trim_whitespace=False)
    sources = SourceSerializer(many=True, max_length=10, default=list)
    cards = serializers.ListField(
        child=serializers.CharField(max_length=64), max_length=8, default=list
    )
    actions = serializers.ListField(
        child=serializers.CharField(max_length=32), max_length=4, default=list
    )
    signature = serializers.CharField(max_length=128)

    def validate(self, turn):
        if not sharing.verify(turn, turn.pop("signature")):
            raise serializers.ValidationError("This reply can't be verified.")
        return turn


class ShareSerializer(serializers.Serializer):
    turns = SharedTurnSerializer(many=True, min_length=1, max_length=MAX_SHARED_TURNS)


def action_for(kind):
    url = {"booking": settings.BOOKING_URL, "resume": settings.RESUME_URL}.get(kind)
    label = {"booking": "Book a call", "resume": "View résumé"}.get(kind)
    return {"kind": kind, "label": label, "url": url} if url else None


def present(turn):
    """A stored turn as the UI expects it, with cards and buttons resolved now."""
    projects = load_projects()
    actions = [action_for(kind) for kind in turn["actions"]]
    return {
        "question": turn["question"],
        "kind": turn["kind"],
        "reply": turn["reply"],
        "sources": turn["sources"],
        "cards": [projects[i] for i in turn["cards"] if i in projects],
        "actions": [a for a in actions if a],
        # Lets a visitor continue the chat and share it again: stored turns were
        # verified on the way in, so they can be re-signed as they are.
        "share": {
            "cards": turn["cards"],
            "actions": turn["actions"],
            "signature": sharing.sign(turn),
        },
    }


@api_view(["POST"])
@throttle_classes([ShareThrottle])
def create_share(request):
    payload = ShareSerializer(data=request.data)
    if not payload.is_valid():
        return Response(
            {"error": "invalid_request", "detail": payload.errors},
            status=status.HTTP_400_BAD_REQUEST,
        )
    turns = payload.validated_data["turns"]
    first_question = turns[0]["question"]
    title = "Job match" if turns[0]["kind"] == "job" else first_question
    chat = SharedChat.objects.create(title=title[:140], turns=turns)
    return Response({"id": chat.id, "url": f"/s/{chat.id}"}, status=status.HTTP_201_CREATED)


@api_view(["GET"])
def get_share(request, share_id):
    chat = get_object_or_404(SharedChat, pk=share_id)
    return Response(
        {
            "id": chat.id,
            "title": chat.title,
            "created_at": chat.created_at.isoformat(),
            "turns": [present(turn) for turn in chat.turns],
        }
    )
