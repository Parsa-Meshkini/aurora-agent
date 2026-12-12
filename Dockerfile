# --- Build the React frontend ---
FROM node:24-alpine AS frontend
WORKDIR /app/frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY frontend/ ./
RUN npm run build

# --- Django API + static frontend ---
FROM python:3.13-slim
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    FRONTEND_DIST=/app/frontend/dist
WORKDIR /app/backend

COPY backend/requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

COPY backend/ ./
COPY --from=frontend /app/frontend/dist /app/frontend/dist

# /app/data holds the SQLite database (shared chats); compose mounts a volume there.
RUN DEBUG=True python manage.py collectstatic --noinput -v0 \
    && useradd --system --uid 10001 aurora \
    && mkdir -p /app/data \
    && chown -R aurora /app
USER aurora
ENV DATABASE_PATH=/app/data/aurora.sqlite3

EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/api/health/', timeout=4)"

# Apply migrations, then serve. One worker so the in-memory rate limiter is
# shared; threads handle the I/O-bound Gemini calls.
CMD ["sh", "-c", "python manage.py migrate --noinput -v0 && exec gunicorn aurora_backend.wsgi:application \"$@\"", "--", \
     "--bind", "0.0.0.0:8000", \
     "--workers", "1", "--threads", "8", \
     "--timeout", "60", "--graceful-timeout", "20", "--keep-alive", "5", \
     "--worker-tmp-dir", "/dev/shm", \
     "--limit-request-line", "4094", "--limit-request-fields", "50", \
     "--forwarded-allow-ips", "*", \
     "--access-logfile", "-", \
     "--access-logformat", "%(h)s %(t)s \"%(r)s\" %(s)s %(b)s %(M)sms"]
