"""Signed replies, so a share link can only show what Aurora really said.

Every finished reply comes with an HMAC over the question, the reply and
whatever the tools showed. /api/share/ only accepts turns whose signature
checks out, so nobody can publish a fake "Aurora said ..." page on this domain.
"""

import json

from django.utils.crypto import constant_time_compare, salted_hmac

SALT = "aurora.share.v1"


def canonical(turn):
    """The exact fields a signature covers, in a stable encoding."""
    return json.dumps(
        {
            "question": turn["question"].strip(),
            "kind": turn.get("kind") or "text",
            "reply": turn["reply"],
            "sources": [
                {"id": s["id"], "title": s["title"], "url": s["url"]} for s in turn["sources"]
            ],
            "cards": list(turn["cards"]),
            "actions": list(turn["actions"]),
        },
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    )


def sign(turn):
    return salted_hmac(SALT, canonical(turn), algorithm="sha256").hexdigest()


def verify(turn, signature):
    return constant_time_compare(sign(turn), signature or "")
