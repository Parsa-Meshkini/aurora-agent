import os
from pathlib import Path

from django.core.exceptions import ImproperlyConfigured
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


def env_list(name, default=""):
    return [item.strip() for item in os.getenv(name, default).split(",") if item.strip()]


# === Security ===
DEBUG = os.getenv("DEBUG", "False").lower() in ("true", "1")

SECRET_KEY = os.getenv("SECRET_KEY")
if not SECRET_KEY:
    if not DEBUG:
        raise ImproperlyConfigured("SECRET_KEY must be set when DEBUG is off.")
    SECRET_KEY = "dev-only-insecure-key"  # noqa: S105 - DEBUG-only fallback

ALLOWED_HOSTS = env_list("ALLOWED_HOSTS", "localhost,127.0.0.1")

# Same-origin in production (Django serves the built frontend), so CORS is only
# needed for the Vite dev server.
CORS_ALLOWED_ORIGINS = env_list(
    "CORS_ALLOWED_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173"
)
CSRF_TRUSTED_ORIGINS = env_list("CSRF_TRUSTED_ORIGINS")

# Running behind nginx/Caddy which terminates TLS.
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
SESSION_COOKIE_SECURE = not DEBUG
CSRF_COOKIE_SECURE = not DEBUG
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = "strict-origin-when-cross-origin"
SECURE_CROSS_ORIGIN_OPENER_POLICY = "same-origin"
X_FRAME_OPTIONS = "DENY"
# Only set once HTTPS is confirmed working (production: 31536000).
SECURE_HSTS_SECONDS = int(os.getenv("SECURE_HSTS_SECONDS", "0"))

SILENCED_SYSTEM_CHECKS = [
    # No cookies, sessions or logins: the JSON API has nothing for CSRF to protect.
    "security.W003",
    # nginx redirects HTTP to HTTPS before requests reach Django.
    "security.W008",
    # HSTS covers this host only. includeSubDomains would force HTTPS on every
    # *.parsameshkini.com site, and preload is near-irreversible; both are
    # domain-wide decisions, not this app's.
    "security.W005",
    "security.W021",
]

# Chat payloads are tiny; reject anything large before parsing.
DATA_UPLOAD_MAX_MEMORY_SIZE = 64 * 1024

# === Installed Apps ===
INSTALLED_APPS = [
    "django.contrib.contenttypes",
    "django.contrib.auth",
    "django.contrib.staticfiles",
    # Third-party
    "rest_framework",
    "corsheaders",
    # Local
    "chat",
]

# === Middleware ===
MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "chat.middleware.SecurityHeadersMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "corsheaders.middleware.CorsMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "aurora_backend.urls"

# === Frontend build (served by Django + WhiteNoise) ===
FRONTEND_DIST = Path(os.getenv("FRONTEND_DIST", BASE_DIR.parent / "frontend" / "dist"))

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [FRONTEND_DIST],
        "APP_DIRS": True,
        "OPTIONS": {"context_processors": ["django.template.context_processors.request"]},
    },
]

WSGI_APPLICATION = "aurora_backend.wsgi.application"

# SQLite holds shared conversations. In Docker it lives on a named volume
# (DATABASE_PATH=/app/data/aurora.sqlite3), since the container is read-only.
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": os.getenv("DATABASE_PATH", BASE_DIR / "db.sqlite3"),
    }
}

LANGUAGE_CODE = "en-us"
TIME_ZONE = "UTC"
USE_I18N = True
USE_TZ = True

# === Static Files ===
STATIC_URL = "/static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
STORAGES = {
    "staticfiles": {"BACKEND": "whitenoise.storage.CompressedStaticFilesStorage"},
}
# Serves dist/ at the site root (/assets/*, favicon, logo, ...).
WHITENOISE_ROOT = FRONTEND_DIST if FRONTEND_DIST.exists() else None
WHITENOISE_IMMUTABLE_FILE_TEST = r"^/assets/"

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# === DRF ===
REST_FRAMEWORK = {
    "DEFAULT_RENDERER_CLASSES": ["rest_framework.renderers.JSONRenderer"],
    "DEFAULT_PARSER_CLASSES": ["rest_framework.parsers.JSONParser"],
    "DEFAULT_AUTHENTICATION_CLASSES": [],
    "DEFAULT_PERMISSION_CLASSES": [],
    "UNAUTHENTICATED_USER": None,
    "DEFAULT_THROTTLE_RATES": {
        "chat_burst": os.getenv("CHAT_RATE_BURST", "10/min"),
        "chat_daily": os.getenv("CHAT_RATE_DAILY", "200/day"),
        "chat_share": os.getenv("CHAT_RATE_SHARE", "20/hour"),
        # Guessing the insights token: a handful of tries per hour.
        "insights": "30/hour",
    },
    # One reverse proxy in front: trust the last X-Forwarded-For hop.
    "NUM_PROXIES": int(os.getenv("NUM_PROXIES", "1")),
}

# In-process cache holds rate-limit counters; gunicorn runs a single worker so
# every thread shares it. Counters reset when the container restarts.
CACHES = {"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}}

# === Gemini ===
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
GEMINI_TIMEOUT_SECONDS = int(os.getenv("GEMINI_TIMEOUT_SECONDS", "30"))
# Site-wide ceiling on Gemini calls per UTC day, whatever the number of visitors.
CHAT_GLOBAL_DAILY_LIMIT = int(os.getenv("CHAT_GLOBAL_DAILY_LIMIT", "1500"))

# Reference material Aurora searches and cites (see chat/knowledge.py).
KNOWLEDGE_DIR = Path(os.getenv("KNOWLEDGE_DIR", BASE_DIR / "knowledge"))
GITHUB_USERNAME = os.getenv("GITHUB_USERNAME", "Parsa-Meshkini")
# Optional: raises GitHub's API rate limit for the activity tool and sync_knowledge.
GITHUB_TOKEN = os.getenv("GITHUB_TOKEN", "")
# Buttons Aurora can offer (Google Calendar booking page, résumé PDF). Set either
# to an empty string to turn that button off.
BOOKING_URL = os.getenv("BOOKING_URL", "https://calendar.app.google/yFkCXzsntSHesvcA6")
RESUME_URL = os.getenv("RESUME_URL", "https://www.parsameshkini.com/ParsaMeshkiniResume.pdf")
# Sites allowed to frame the chat page with the embed widget (/embed.js).
EMBED_ALLOWED_ORIGINS = env_list(
    "EMBED_ALLOWED_ORIGINS", "https://www.parsameshkini.com,https://parsameshkini.com"
)
# Private /insights dashboard: unset means the page and API don't exist.
INSIGHTS_TOKEN = os.getenv("INSIGHTS_TOKEN", "")
INSIGHTS_RETENTION_DAYS = int(os.getenv("INSIGHTS_RETENTION_DAYS", "90"))
# Model calls allowed for tools within one reply.
CHAT_MAX_TOOL_CALLS = int(os.getenv("CHAT_MAX_TOOL_CALLS", "3"))

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "handlers": {"console": {"class": "logging.StreamHandler"}},
    "root": {"handlers": ["console"], "level": "INFO"},
}
