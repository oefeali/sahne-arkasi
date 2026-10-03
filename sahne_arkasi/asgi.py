"""SAHNE ARKASI için ASGI yapılandırması (varsayılan: üretim ayarları)."""
import os

from django.core.asgi import get_asgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'sahne_arkasi.settings.prod')

application = get_asgi_application()
