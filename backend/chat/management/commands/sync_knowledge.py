"""Refresh backend/knowledge/ from public GitHub READMEs.

    python manage.py sync_knowledge                  # every public, non-fork repo
    python manage.py sync_knowledge Jarvis weatherpulse

Writes knowledge/github-<repo>.md with a title/url header. Hand-written files
(anything not starting with "github-") are never touched. Set GITHUB_TOKEN to
raise the API rate limit.
"""

import json
import os
import re
import urllib.error
import urllib.request
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

API = "https://api.github.com"
MAX_CODE_LINES = 12


def github(path, raw=False):
    headers = {"Accept": "application/vnd.github.raw" if raw else "application/vnd.github+json"}
    if token := os.getenv("GITHUB_TOKEN"):
        headers["Authorization"] = f"Bearer {token}"
    # The URL is always https://api.github.com/..., never user-controlled.
    request = urllib.request.Request(f"{API}{path}", headers=headers)  # noqa: S310
    with urllib.request.urlopen(request, timeout=20) as response:  # noqa: S310
        body = response.read().decode("utf-8")
    return body if raw else json.loads(body)


def clean_readme(text):
    """Keep the prose; drop badges, images, HTML and long code listings."""
    text = re.sub(r"<!--.*?-->", "", text, flags=re.S)
    text = re.sub(r"\[!\[[^\]]*\]\([^)]*\)\]\([^)]*\)", "", text)  # linked badges
    text = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", text)  # images
    text = re.sub(r"</?[a-zA-Z][^>]*>", "", text)  # inline HTML

    def shorten_code(match):
        lines = match.group(0).splitlines()
        return match.group(0) if len(lines) <= MAX_CODE_LINES + 2 else ""

    text = re.sub(r"```.*?```", shorten_code, text, flags=re.S)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip() + "\n"


def display_name(repo, readme):
    """The README's own title ("# WeatherPulse — ..."), else a tidied repo name."""
    prose = re.sub(r"```.*?```", "", readme, flags=re.S)
    if match := re.search(r"^# +(.+)$", prose, re.M):
        title = re.split(r" [—–:-] | \(", match.group(1))[0]
        title = re.sub(r"^\W+", "", title).strip(" *_`")
        if 0 < len(title) <= 40 and not title.startswith(("Hi", "Hello")):
            return title
    return " ".join(w[:1].upper() + w[1:] for w in re.split(r"[-_]", repo) if w)


def existing_title(path):
    if path.exists() and (match := re.search(r"^title: *(.+)$", path.read_text(), re.M)):
        return match.group(1).strip()
    return None


class Command(BaseCommand):
    help = "Download public GitHub READMEs into the knowledge directory."

    def add_arguments(self, parser):
        parser.add_argument("repos", nargs="*", help="Repository names (default: all public)")
        parser.add_argument("--user", default=settings.GITHUB_USERNAME)

    def handle(self, *args, repos, user, **options):
        out_dir = Path(settings.KNOWLEDGE_DIR)
        out_dir.mkdir(parents=True, exist_ok=True)
        if not repos:
            listing = github(f"/users/{user}/repos?type=owner&per_page=100")
            repos = [r["name"] for r in listing if not r["fork"] and not r["private"]]

        for name in repos:
            try:
                meta = github(f"/repos/{user}/{name}")
                readme = github(f"/repos/{user}/{name}/readme", raw=True)
            except urllib.error.HTTPError as exc:
                if exc.code == 404:
                    self.stdout.write(f"skip  {name} (no README)")
                    continue
                raise CommandError(f"{name}: {exc}") from exc
            body = clean_readme(readme)
            if len(body) < 200:
                self.stdout.write(f"skip  {name} (README too short)")
                continue
            path = out_dir / f"github-{name.lower()}.md"
            # A title edited by hand survives the next sync.
            title = existing_title(path) or (
                "GitHub profile" if name == user else display_name(name, readme)
            )
            header = f"---\ntitle: {title}\nurl: {meta['html_url']}\n---\n"
            if meta.get("description"):
                header += f"\n> {meta['description']}\n\n"
            path.write_text(header + body, encoding="utf-8")
            self.stdout.write(f"wrote {path.relative_to(out_dir.parent)} ({len(body)} chars)")
