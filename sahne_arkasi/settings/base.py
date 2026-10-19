"""
SAHNE ARKASI — ortak Django ayarları.

Yapılandırma ortam değişkenleriyle (12-factor) yapılır; yerelde proje
kökündeki `.env` dosyası okunur (bkz. `.env.example`). Ortama özgü ayarlar
`dev.py`, `prod.py` ve `test.py` içindedir.
"""
import os
from pathlib import Path

import dj_database_url
from django.contrib.messages import constants as message_constants
from dotenv import load_dotenv

# Projenin kök dizini (manage.py'nin bulunduğu klasör)
BASE_DIR = Path(__file__).resolve().parent.parent.parent

load_dotenv(BASE_DIR / '.env')


def env(name, default=None):
    return os.environ.get(name, default)


def env_bool(name, default=False):
    deger = os.environ.get(name)
    if deger is None:
        return default
    return deger.strip().lower() in {'1', 'true', 'yes', 'on', 'evet'}


def env_list(name, default=''):
    return [
        parca.strip()
        for parca in os.environ.get(name, default).split(',')
        if parca.strip()
    ]


SECRET_KEY = env('DJANGO_SECRET_KEY', '')
DEBUG = False
ALLOWED_HOSTS = env_list('DJANGO_ALLOWED_HOSTS')
CSRF_TRUSTED_ORIGINS = env_list('DJANGO_CSRF_TRUSTED_ORIGINS')

# Render vb. barındırıcılar dış adresi kendisi bildirir
_dis_adres = env('RENDER_EXTERNAL_HOSTNAME')
if _dis_adres:
    ALLOWED_HOSTS.append(_dis_adres)
    CSRF_TRUSTED_ORIGINS.append(f'https://{_dis_adres}')


# ---------------------------------------------------------------------------
# Uygulamalar ve ara katmanlar
# ---------------------------------------------------------------------------
INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'sahne',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    # CSP, Permissions-Policy ve oturumlu sayfalar için önbellek yasağı (bkz. middleware.py)
    'sahne.middleware.GuvenlikBasliklariMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
    # Oturumdaki kullanıcının etkin topluluğunu ve rolünü belirler
    'sahne.middleware.AktifToplulukMiddleware',
    # Ziyaretçi hesabını salt okunur tutar (kimlik doğrulamadan sonra gelmelidir)
    'sahne.middleware.ZiyaretciKorumaMiddleware',
]

ROOT_URLCONF = 'sahne_arkasi.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
                'sahne.context_processors.topluluk',
                'sahne.context_processors.bildirimler',
                'sahne.context_processors.site',
            ],
        },
    },
]

WSGI_APPLICATION = 'sahne_arkasi.wsgi.application'
ASGI_APPLICATION = 'sahne_arkasi.asgi.application'


# ---------------------------------------------------------------------------
# Veritabanı: DATABASE_URL varsa (PostgreSQL vb.), yoksa yerel SQLite
# ---------------------------------------------------------------------------
if env('DATABASE_URL'):
    DATABASES = {
        'default': dj_database_url.parse(
            env('DATABASE_URL'), conn_max_age=600, conn_health_checks=True
        )
    }
else:
    # Render'da (RENDER ortam değişkeni tanımlıdır) yazılabilir tek yer geçici disktir. Ücretsiz demo için
    # veritabanı servisi gerekmez (ücretsiz Render PostgreSQL süre dolunca silinir): SQLite dosyası her açılışta
    # sıfırdan kurulur ve demo verisi yeniden yüklenir (docker/entrypoint.sh). Kalıcı veri için DATABASE_URL verin.
    _varsayilan_db = '/tmp/sahne-arkasi.sqlite3' if env('RENDER') else str(BASE_DIR / 'db.sqlite3')
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.sqlite3',
            'NAME': env('SA_DB_YOLU', _varsayilan_db),
            # eşzamanlı yazmalarda ("database is locked") biraz daha sabırlı ol
            'OPTIONS': {'timeout': 20},
        }
    }

# Veriler kalıcı değilse (ör. Render'da veritabanı servisi yok, geçici disk) kayıt sayfası kullanıcıyı uyarır
SA_GECICI_VERI = env_bool('SA_GECICI_VERI', bool(env('RENDER')) and not env('DATABASE_URL'))

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'


# ---------------------------------------------------------------------------
# Kimlik doğrulama
# ---------------------------------------------------------------------------
AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {
        'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
        'OPTIONS': {'min_length': 10},
    },
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]

LOGIN_URL = 'sahne:giris'
LOGIN_REDIRECT_URL = 'sahne:dashboard'
LOGOUT_REDIRECT_URL = 'sahne:anasayfa'

# Kaba kuvvet koruması (bkz. sahne/throttle.py)
SA_GIRIS_MAKS_DENEME = int(env('SA_GIRIS_MAKS_DENEME', '5'))          # IP + kullanıcı adı başına
SA_GIRIS_KULLANICI_MAKS = int(env('SA_GIRIS_KULLANICI_MAKS', '20'))   # yalnızca kullanıcı adı başına (IP'den bağımsız)
SA_GIRIS_KILIT_SANIYE = int(env('SA_GIRIS_KILIT_SANIYE', '900'))
SA_KAYIT_MAKS_SAATTE = int(env('SA_KAYIT_MAKS_SAATTE', '20'))         # IP başına saatlik yeni hesap
SA_ZIYARETCI_MAKS_SAATTE = int(env('SA_ZIYARETCI_MAKS_SAATTE', '60'))  # IP başına saatlik ziyaretçi girişi
SA_SOHBET_MAKS_DAKIKADA = int(env('SA_SOHBET_MAKS_DAKIKADA', '20'))    # üye başına dakikalık sohbet mesajı
# Kullanıcı girdisi boyut sınırları (depolama ve CPU kötüye kullanımına karşı)
SA_MAKS_METIN_KARAKTER = int(env('SA_MAKS_METIN_KARAKTER', '500000'))  # senaryo metni
# Ziyaretçi modu: parolasız, salt okunur gezinme hesabı (herkese açık demo siteleri için).
# Demo verisi yükleniyorsa (SA_DEMO_YUKLE=1) varsayılan olarak açılır.
SA_ZIYARETCI_KULLANICI = 'ziyaretci'
SA_ZIYARETCI_MODU = env_bool('SA_ZIYARETCI_MODU', env_bool('SA_DEMO_YUKLE', False))

# Android uygulaması (TWA, GR-03 m2): paket adı ve imza sertifikasının SHA-256 parmak izleri
# (virgülle ayrılır). İkisi de verilince /.well-known/assetlinks.json uygulamayı siteyle eşler.
SA_ANDROID_PAKET = env('SA_ANDROID_PAKET', '')
SA_ANDROID_SHA256 = env_list('SA_ANDROID_SHA256')

# Ters vekil (reverse proxy) arkasındaysa istemci IP'si X-Forwarded-For'dan alınır.
# Başlığın SOL tarafını istemci istediği gibi yazabilir; yalnızca güvenilir vekillerin
# eklediği SAĞ taraf güvenilirdir. SA_VEKIL_SAYISI: sizinle istemci arasındaki, başlığa
# adres ekleyen güvenilir vekil sayısı (sağdan o kadarıncı adres istemci sayılır).
SA_PROXY_ARKASINDA = env_bool('SA_PROXY_ARKASINDA', False)
# Varsayılan 1: en sağdaki adresi yalnızca en yakın güvenilir vekil yazar, istemci değiştiremez.
# Render'da canlıda ölçüldü: 1 ile kilit tam 6. başarısız denemede devreye girer ve her istekte
# farklı sahte başlık işe yaramaz. Bkz. docs/SECURITY_AUDIT.md ("Live lockout experiment").
SA_VEKIL_SAYISI = max(1, int(env('SA_VEKIL_SAYISI', '1')))


# ---------------------------------------------------------------------------
# Uluslararasılaştırma
# ---------------------------------------------------------------------------
LANGUAGE_CODE = 'tr'
TIME_ZONE = 'Europe/Istanbul'
USE_I18N = True
USE_TZ = True


# ---------------------------------------------------------------------------
# Statik ve yüklenen dosyalar
# ---------------------------------------------------------------------------
STATIC_URL = 'static/'
STATIC_ROOT = BASE_DIR / 'staticfiles'

# Yüklenen senaryo dosyaları HERKESE AÇIK DEĞİLDİR: URL ile sunulmaz,
# yalnızca yetki denetimli görünümlerden indirilir (bkz. views/senaryo.py).
MEDIA_ROOT = Path(env('SA_MEDIA_YOLU', str(BASE_DIR / 'media')))
SA_MAKS_DOSYA_MB = int(env('SA_MAKS_DOSYA_MB', '10'))

STORAGES = {
    'default': {'BACKEND': 'django.core.files.storage.FileSystemStorage'},
    'staticfiles': {'BACKEND': 'django.contrib.staticfiles.storage.StaticFilesStorage'},
}


# ---------------------------------------------------------------------------
# E-posta (parola sıfırlama ve prova hatırlatmaları)
# ---------------------------------------------------------------------------
EMAIL_BACKEND = env('EMAIL_BACKEND', 'django.core.mail.backends.console.EmailBackend')
EMAIL_HOST = env('EMAIL_HOST', 'localhost')
EMAIL_PORT = int(env('EMAIL_PORT', '587'))
EMAIL_HOST_USER = env('EMAIL_HOST_USER', '')
EMAIL_HOST_PASSWORD = env('EMAIL_HOST_PASSWORD', '')
EMAIL_USE_TLS = env_bool('EMAIL_USE_TLS', True)
DEFAULT_FROM_EMAIL = env('DEFAULT_FROM_EMAIL', 'Sahne Arkası <bildirim@sahnearkasi.example>')


# ---------------------------------------------------------------------------
# Site bilgileri (e-postalarda ve gizlilik sayfasında kullanılır)
# ---------------------------------------------------------------------------
SITE_ADI = env('SITE_ADI', 'Sahne Arkası')
SITE_URL = env('SITE_URL', 'http://127.0.0.1:8000').rstrip('/')
# Web Push (GR-02/03 m3): anahtar çifti `python manage.py bildirim_anahtari` ile üretilir; ikisi de yoksa
# push kapalıdır (zil düğmesi yalnızca sayfa açıkken bildirim gösterir). İletişim: push servisleri sorun
# olursa buraya yazar; https:// adresi ya da mailto: olmalı.
SA_VAPID_ACIK = env('SA_VAPID_ACIK', '')
SA_VAPID_GIZLI = env('SA_VAPID_GIZLI', '')
SA_VAPID_ILETISIM = env('SA_VAPID_ILETISIM', SITE_URL)
# Zamanlayıcı (GR-04): GitHub Actions saatte bir `POST /zamanlayici/hatirlat/` çağırır ve prova hatırlatmalarını
# çalıştırır (`Authorization: Bearer <anahtar>`). Boşsa uç kapalıdır (404). Uzun, rastgele bir değer verin.
SA_ZAMANLAYICI_ANAHTARI = env('SA_ZAMANLAYICI_ANAHTARI', '')
SITE_ILETISIM_EPOSTA = env('SITE_ILETISIM_EPOSTA', '')
SITE_SORUMLU = env('SITE_SORUMLU', '')
SITE_GITHUB_URL = env('SITE_GITHUB_URL', '')


# ---------------------------------------------------------------------------
# Güvenlik başlıkları ve oturum
# ---------------------------------------------------------------------------
X_FRAME_OPTIONS = 'DENY'
# İçerik Güvenliği Politikası: yalnızca kendi kaynağımızdan betik/yazı tipi/görsel; satır içi
# betik yok (XSS'in etkisini sınırlar). Boş bırakılırsa CSP gönderilmez.
SA_CSP = env('SA_CSP', "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; "
                       "img-src 'self' data:; font-src 'self'; connect-src 'self'; object-src 'none'; "
                       "base-uri 'self'; form-action 'self'; frame-ancestors 'none'")
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = 'same-origin'
SESSION_COOKIE_SAMESITE = 'Lax'
CSRF_COOKIE_SAMESITE = 'Lax'
SESSION_COOKIE_AGE = 60 * 60 * 24 * 14  # 14 gün


# ---------------------------------------------------------------------------
# Günlükleme
# ---------------------------------------------------------------------------
LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'formatters': {
        'basit': {'format': '{asctime} {levelname} {name}: {message}', 'style': '{'},
    },
    'handlers': {
        'konsol': {'class': 'logging.StreamHandler', 'formatter': 'basit'},
    },
    'root': {'handlers': ['konsol'], 'level': env('SA_LOG_SEVIYESI', 'INFO')},
}


# ---------------------------------------------------------------------------
# Mesaj çerçevesi — Bootstrap uyumlu CSS sınıfları
# ---------------------------------------------------------------------------
MESSAGE_TAGS = {
    message_constants.DEBUG: 'secondary',
    message_constants.INFO: 'info',
    message_constants.SUCCESS: 'success',
    message_constants.WARNING: 'warning',
    message_constants.ERROR: 'danger',
}
