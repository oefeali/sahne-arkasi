# syntax=docker/dockerfile:1
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    DJANGO_SETTINGS_MODULE=sahne_arkasi.settings.prod \
    SA_MEDIA_YOLU=/data/media \
    PORT=8000

WORKDIR /app

# Bağımlılıklar ayrı katmanda: kod değişince yeniden kurulmaz
COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .

# Statik dosyaları imaj içine topla (yalnızca derleme için geçici değerlerle)
RUN DJANGO_SECRET_KEY=yalnizca-derleme DJANGO_ALLOWED_HOSTS=localhost \
    python manage.py collectstatic --noinput

# Kök olmayan kullanıcı + yüklenen dosyalar için kalıcı dizin
RUN useradd --create-home --uid 1000 app \
    && mkdir -p /data/media \
    && chown -R app:app /app /data
USER app
VOLUME ["/data/media"]

EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
    CMD python -c "import os,urllib.request as u; u.urlopen('http://127.0.0.1:%s/saglik/' % os.environ.get('PORT','8000'), timeout=4)" || exit 1

CMD ["sh", "docker/entrypoint.sh"]
