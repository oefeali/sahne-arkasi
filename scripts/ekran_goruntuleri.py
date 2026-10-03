"""
README/docs için gerçek uygulama ekran görüntülerini üretir.

Geçici bir SQLite veritabanı kurar, demo verisini yükler, geliştirme sunucusunu başlatır,
kurulu Edge/Chrome ile (ayrı tarayıcı indirmeden) sayfalara rollerle giriş yapıp
`docs/img/` altına PNG kaydeder.

    pip install -r requirements-docs.txt
    python scripts/ekran_goruntuleri.py                 # Windows'ta Edge, diğerlerinde Chrome
    python scripts/ekran_goruntuleri.py --channel chrome
"""
import argparse
import os
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

from playwright.sync_api import sync_playwright

KOK = Path(__file__).resolve().parent.parent
CIKTI = KOK / 'docs' / 'img'
PAROLA = 'ekran-goruntusu-parola-1'


def bos_port():
    with socket.socket() as s:
        s.bind(('127.0.0.1', 0))
        return s.getsockname()[1]


def komut(*args, env):
    subprocess.run([sys.executable, 'manage.py', *args], cwd=KOK, env=env, check=True,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def sunucuyu_bekle(adres, sure=40):
    bitis = time.time() + sure
    while time.time() < bitis:
        try:
            urllib.request.urlopen(f'{adres}/saglik/', timeout=2)
            return
        except OSError:
            time.sleep(0.5)
    raise SystemExit('Sunucu başlamadı.')


def giris(sayfa, adres, kullanici):
    sayfa.context.clear_cookies()
    sayfa.goto(f'{adres}/giris/')
    sayfa.fill('input[name=username]', kullanici)
    sayfa.fill('input[name=password]', PAROLA)
    sayfa.click('button[type=submit]')
    sayfa.wait_for_url(f'{adres}/panel/')


def cek(sayfa, adres, yol, dosya, *, tam=False, bekle=400):
    sayfa.goto(f'{adres}{yol}')
    sayfa.wait_for_load_state('networkidle')
    sayfa.wait_for_timeout(bekle)
    sayfa.screenshot(path=str(CIKTI / dosya), full_page=tam)
    print(f'  ✓ {dosya}')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--channel', default='msedge' if os.name == 'nt' else 'chrome')
    args = ap.parse_args()

    CIKTI.mkdir(parents=True, exist_ok=True)
    gecici = Path(tempfile.mkdtemp(prefix='sahne_ekran_'))
    env = {
        **os.environ,
        'DJANGO_SETTINGS_MODULE': 'sahne_arkasi.settings.dev',
        'SA_DB_YOLU': str(gecici / 'ekran.sqlite3'),
        'SA_MEDIA_YOLU': str(gecici / 'media'),
        'PYTHONIOENCODING': 'utf-8',
    }
    print('Demo verisi hazırlanıyor…')
    komut('migrate', '--noinput', env=env)
    komut('demo_veri', '--parola', PAROLA, env=env)

    port = bos_port()
    adres = f'http://127.0.0.1:{port}'
    sunucu = subprocess.Popen(
        [sys.executable, 'manage.py', 'runserver', f'127.0.0.1:{port}', '--noreload'],
        cwd=KOK, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    try:
        sunucuyu_bekle(adres)
        with sync_playwright() as p:
            tarayici = p.chromium.launch(channel=args.channel)
            masaustu = tarayici.new_context(viewport={'width': 1440, 'height': 900}, locale='tr-TR')
            # Hatırlatma modalı ekran görüntülerini kapatmasın
            masaustu.add_init_script("sessionStorage.setItem('sa_hatirlatma_gosterildi', '1')")
            sayfa = masaustu.new_page()

            print('Genel:')
            cek(sayfa, adres, '/', '01-ana-sayfa.png')

            print('Yönetmen (deniz):')
            giris(sayfa, adres, 'deniz')
            cek(sayfa, adres, '/panel/', '02-panel-yonetmen.png')
            cek(sayfa, adres, '/takvim/', '03-takvim.png')
            cek(sayfa, adres, '/senaryolar/1/diff/1/2/', '05-senaryo-diff.png')
            cek(sayfa, adres, '/gorevler/', '07-gorev-panosu.png')
            cek(sayfa, adres, '/topluluk/', '08-topluluk-uyeler.png')
            cek(sayfa, adres, '/provalar/yeni/', '09-prova-planla.png', tam=True)

            print('Oyuncu (aylin):')
            giris(sayfa, adres, 'aylin')
            cek(sayfa, adres, '/panel/', '10-panel-oyuncu.png')
            sayfa.goto(f'{adres}/provalar/2/')
            sayfa.wait_for_load_state('networkidle')
            sayfa.locator('text=Katılacak mısın?').scroll_into_view_if_needed()
            sayfa.wait_for_timeout(300)
            sayfa.screenshot(path=str(CIKTI / '04-prova-yoklama.png'), full_page=True)
            print('  ✓ 04-prova-yoklama.png')
            cek(sayfa, adres, '/senaryolar/1/repliklerim/?sadece=1', '06-repliklerim.png')
            cek(sayfa, adres, '/karakterler/', '11-karakter-agaci.png')

            print('Mobil (aylin):')
            mobil = tarayici.new_context(
                viewport={'width': 390, 'height': 844}, device_scale_factor=2,
                locale='tr-TR', is_mobile=True, has_touch=True,
            )
            mobil.add_init_script("sessionStorage.setItem('sa_hatirlatma_gosterildi', '1')")
            m = mobil.new_page()
            giris(m, adres, 'aylin')
            cek(m, adres, '/panel/', '12-mobil-panel.png')
            cek(m, adres, '/takvim/', '13-mobil-takvim.png')
            tarayici.close()
    finally:
        sunucu.terminate()
        try:
            sunucu.wait(timeout=10)
        except subprocess.TimeoutExpired:
            sunucu.kill()
    print(f'\nBitti → {CIKTI}')


if __name__ == '__main__':
    main()
