#!/usr/bin/env python
"""SAHNE ARKASI — Django yönetim aracı (komut satırı yardımcı programı)."""
import os
import sys


def main():
    # Yerelde varsayılan geliştirme ayarları; üretimde DJANGO_SETTINGS_MODULE verilir
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'sahne_arkasi.settings.dev')
    try:
        from django.core.management import execute_from_command_line
    except ImportError as exc:
        raise ImportError(
            "Django içe aktarılamadı. Sanal ortamın etkin olduğundan ve "
            "bağımlılıkların kurulu olduğundan emin olun "
            "(pip install -r requirements-dev.txt)."
        ) from exc
    execute_from_command_line(sys.argv)


if __name__ == '__main__':
    main()
