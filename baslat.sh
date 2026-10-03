#!/usr/bin/env sh
# SAHNE ARKASI — macOS / Linux için tek komutla başlatma.
# Kullanım:  sh baslat.sh        (ilk çalıştırmada demo verisi yüklenir)
set -e
cd "$(dirname "$0")"

PYTHON="${PYTHON:-python3}"
if ! command -v "$PYTHON" >/dev/null 2>&1; then
    echo "HATA: Python 3.12+ bulunamadı ($PYTHON)." >&2
    exit 1
fi

ILK_KURULUM=0
[ -f db.sqlite3 ] || ILK_KURULUM=1

[ -d .venv ] || { echo "[1/4] Sanal ortam oluşturuluyor..."; "$PYTHON" -m venv .venv; }
# shellcheck disable=SC1091
. .venv/bin/activate

echo "[2/4] Bağımlılıklar kuruluyor..."
pip install -q --disable-pip-version-check -r requirements.txt

echo "[3/4] Veritabanı hazırlanıyor..."
python manage.py migrate --noinput
if [ "$ILK_KURULUM" = "1" ]; then
    echo "     İlk çalıştırma: demo verisi yükleniyor..."
    python manage.py demo_veri --parola sahne-demo-2026 --yonetici
    echo "     Demo giriş: deniz (yönetmen) / aylin (oyuncu) / tuna (teknik) — parola: sahne-demo-2026 (yalnızca yerel geliştirme)"
fi

echo "[4/4] Sunucu başlatılıyor: http://127.0.0.1:8000/  (durdurmak için CTRL+C)"
exec python manage.py runserver
