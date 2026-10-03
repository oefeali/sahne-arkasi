"""Test ayarları — hızlı, yalıtılmış ve dış bağımlılıksız."""
import tempfile

from .base import *

DEBUG = False
SECRET_KEY = 'test-anahtari-yalnizca-testler-icin'
ALLOWED_HOSTS = ['testserver', 'localhost']

DATABASES = {'default': {'ENGINE': 'django.db.backends.sqlite3', 'NAME': ':memory:'}}

# Testleri hızlandırmak için zayıf (ve yalnızca test için) parola özeti
PASSWORD_HASHERS = ['django.contrib.auth.hashers.MD5PasswordHasher']

EMAIL_BACKEND = 'django.core.mail.backends.locmem.EmailBackend'
CACHES = {'default': {'BACKEND': 'django.core.cache.backends.locmem.LocMemCache'}}

MEDIA_ROOT = tempfile.mkdtemp(prefix='sahne_arkasi_test_media_')
STORAGES = {
    'default': {'BACKEND': 'django.core.files.storage.FileSystemStorage'},
    'staticfiles': {'BACKEND': 'django.contrib.staticfiles.storage.StaticFilesStorage'},
}
SITE_URL = 'http://testserver'
LOGGING = {'version': 1, 'disable_existing_loggers': True}
