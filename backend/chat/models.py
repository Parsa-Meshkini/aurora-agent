import secrets

from django.db import models


def new_share_id():
    return secrets.token_urlsafe(9)  # 12 URL-safe characters, unguessable


class SharedChat(models.Model):
    """A conversation someone published with a share link.

    `turns` holds verified question/reply pairs (see chat/sharing.py). Cards and
    buttons are stored by id/kind only and resolved again when the chat is shown.
    """

    id = models.CharField(primary_key=True, max_length=16, default=new_share_id, editable=False)
    title = models.CharField(max_length=140)
    turns = models.JSONField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.title


class QuestionLog(models.Model):
    """One question and how it went, for the private insights page.

    Deliberately anonymous: no IP address, user agent or cookie, and rows are
    deleted after INSIGHTS_RETENTION_DAYS.
    """

    ANSWERED = "answered"
    UNANSWERED = "unanswered"  # Aurora said it didn't know
    ERROR = "error"
    STOPPED = "stopped"  # the visitor pressed Stop or left mid-reply
    OUTCOMES = [(o, o) for o in (ANSWERED, UNANSWERED, ERROR, STOPPED)]

    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    question = models.CharField(max_length=500)
    mode = models.CharField(max_length=16, default="chat")
    outcome = models.CharField(max_length=16, choices=OUTCOMES)
    sources = models.PositiveSmallIntegerField(default=0)
    tools = models.JSONField(default=list)
    latency_ms = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.question[:60]
