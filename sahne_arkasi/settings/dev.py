"""Geliştirme ayarları — yalnızca yerel kullanım içindir."""
from .base import *
from .base import env

DEBUG = True

# Geliştirmede anahtar verilmediyse sabit, KASITLI olarak güvensiz bir anahtar
SECRET_KEY = env('DJANGO_SECRET_KEY') or 'dev-only-insecure-key-do-not-use-in-production'

ALLOWED_HOSTS = ['127.0.0.1', 'localhost', '[::1]', 'testserver']

# E-postalar terminale yazılır
EMAIL_BACKEND = env('EMAIL_BACKEND', 'django.core.mail.backends.console.EmailBackend')
