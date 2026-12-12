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
