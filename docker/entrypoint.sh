#!/bin/sh
# Konteyner/barındırıcı başlangıç betiği: migrasyon → (isteğe bağlı demo) → Gunicorn.
set -e

python manage.py migrate --noinput
# Kaba kuvvet sayaçları için paylaşımlı önbellek tablosu (var olan tabloya dokunmaz)
python manage.py createcachetable
# Süresi dolmuş oturum satırlarını temizle (veritabanı şişmesin)
python manage.py clearsessions

# Yalnızca herkese açık DEMO siteleri için: SA_DEMO_YUKLE=1 ve DEMO_PAROLA tanımlıysa
# örnek topluluk yüklenir (komut yeniden çalıştırılabilir; kopya üretmez).
if [ "${SA_DEMO_YUKLE:-0}" = "1" ] && [ -n "${DEMO_PAROLA:-}" ]; then
    python manage.py demo_veri --zorla --parola "$DEMO_PAROLA" || echo "demo_veri atlandı"
fi

exec gunicorn sahne_arkasi.wsgi:application \
    --bind "0.0.0.0:${PORT:-8000}" \
    --workers "${WEB_CONCURRENCY:-2}" \
    --access-logfile - \
    --error-logfile -
