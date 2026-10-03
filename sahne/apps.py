from django.apps import AppConfig


class SahneConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'sahne'
    verbose_name = 'Sahne Arkası'

    def ready(self):
        # Sinyalleri kaydet (otomatik profil, dosya temizliği)
        from . import signals  # noqa: F401
