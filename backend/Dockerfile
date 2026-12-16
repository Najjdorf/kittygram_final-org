FROM python:3.10-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt \
    && useradd --uid 10001 --create-home kitty \
    && mkdir -p /static/static /app/media/cats/images \
    && chown -R kitty:kitty /static /app/media
COPY . .
USER kitty
EXPOSE 8000
CMD ["sh", "-ec", "python manage.py migrate --noinput && python manage.py collectstatic --noinput && exec gunicorn kittygram_backend.wsgi:application --bind 0.0.0.0:8000 --workers 2 --access-logfile -"]
