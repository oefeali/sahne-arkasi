"""SAHNE ARKASI için WSGI yapılandırması (varsayılan: üretim ayarları)."""
import os

from django.core.wsgi import get_wsgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'sahne_arkasi.settings.prod')

application = get_wsgi_application()
