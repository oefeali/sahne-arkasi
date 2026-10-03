"""
Üretim ayarları.

Gerekli ortam değişkenleri: DJANGO_SECRET_KEY, DJANGO_ALLOWED_HOSTS (veya
RENDER_EXTERNAL_HOSTNAME), DATABASE_URL. Ayrıntılar için README'ye bakın.
"""
from django.core.exceptions import ImproperlyConfigured

from .base import *
from .base import ALLOWED_HOSTS, SECRET_KEY, env, env_bool

DEBUG = False

if not SECRET_KEY:
    raise ImproperlyConfigured('Üretimde DJANGO_SECRET_KEY ortam değişkeni zorunludur.')
if not ALLOWED_HOSTS:
    raise ImproperlyConfigured(
        'DJANGO_ALLOWED_HOSTS (veya RENDER_EXTERNAL_HOSTNAME) tanımlı olmalıdır.'
    )

# Statik dosyalar WhiteNoise ile sıkıştırılmış ve içerik-hash'li sunulur.
# (Geliştirmede Django'nun kendi statik sunumu yeterlidir; bu yüzden yalnızca burada.)
MIDDLEWARE = list(MIDDLEWARE)
MIDDLEWARE.insert(1, 'whitenoise.middleware.WhiteNoiseMiddleware')

STORAGES = {
    'default': {'BACKEND': 'django.core.files.storage.FileSystemStorage'},
    'staticfiles': {
        'BACKEND': 'whitenoise.storage.CompressedManifestStaticFilesStorage',
    },
}

# Barındırıcı/konteyner sağlık denetimleri yerel adrese ve düz HTTP ile gelir
ALLOWED_HOSTS = [*ALLOWED_HOSTS, 'localhost', '127.0.0.1']

# Kaba kuvvet sayaçları (sahne/throttle.py) TÜM işçi süreçlerce paylaşılmalı ve yeniden
# başlatmada sıfırlanmamalı: yerel bellek önbelleği süreç başınadır (2 işçi = 2 kat deneme hakkı).
# Tablo `python manage.py createcachetable` ile oluşturulur (docker/entrypoint.sh bunu yapar).
# MAX_ENTRIES yüksek tutulur: düşük sınırda saldırgan sayaçları önbellekten taşırabilir.
CACHES = {
    'default': {
        'BACKEND': 'django.core.cache.backends.db.DatabaseCache',
        'LOCATION': 'sa_onbellek',
        'OPTIONS': {'MAX_ENTRIES': 200_000, 'CULL_FREQUENCY': 10},
    }
}

# HTTPS ve çerez güvenliği
SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')
SECURE_SSL_REDIRECT = env_bool('DJANGO_SSL_REDIRECT', True)
SECURE_REDIRECT_EXEMPT = [r'^saglik/$']  # sağlık denetimi HTTPS'e yönlendirilmez
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SECURE_HSTS_SECONDS = int(env('DJANGO_HSTS_SANIYE', str(60 * 60 * 24 * 365)))
SECURE_HSTS_INCLUDE_SUBDOMAINS = env_bool('DJANGO_HSTS_ALT_ALANLAR', False)

# HSTS'in alt alan adlarını kapsaması ve "preload" listesine giriş geri alınması zor
# kararlardır; bu yüzden varsayılan olarak KAPALIDIR (env ile açılabilir). Bilinçli
# tercih olduğu için ilgili `check --deploy` uyarıları sessize alınır.
SECURE_HSTS_PRELOAD = env_bool('DJANGO_HSTS_PRELOAD', False)
SILENCED_SYSTEM_CHECKS = ['security.W005', 'security.W021']

# Vekil sunucu (Render, Nginx vb.) arkasında istemci IP'si X-Forwarded-For'dadır
SA_PROXY_ARKASINDA = env_bool('SA_PROXY_ARKASINDA', True)
