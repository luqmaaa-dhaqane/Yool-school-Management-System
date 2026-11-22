FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# /data holds the SQLite database, /app/media uploads. Both are Docker volumes in docker-compose.yml,
# so they must exist and belong to the non-root user before the volumes are first mounted.
RUN useradd --create-home appuser \
    && mkdir -p /data /app/media /app/staticfiles \
    && chown -R appuser /app /data
USER appuser

# Default database: SQLite in the /data volume. docker-compose.postgres.yml overrides this.
ENV DATABASE_URL=sqlite:////data/db.sqlite3
EXPOSE 8000

# On every start: apply migrations, refresh roles (safe to repeat), collect static files, then serve.
CMD ["sh", "-c", "python manage.py migrate --noinput && python manage.py finish_update && python manage.py collectstatic --noinput && exec gunicorn config.wsgi:application --bind 0.0.0.0:8000 --workers ${WEB_CONCURRENCY:-3} --access-logfile -"]
