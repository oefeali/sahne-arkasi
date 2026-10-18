"""
Uygulama (PWA) simgelerini logo.svg'den üretir — yüklü Edge/Chrome ile, tarayıcı indirmeden.

    pip install -r requirements-docs.txt
    python scripts/uygulama_ikonlari.py            # Windows: Edge, diğerleri: Chrome
    python scripts/uygulama_ikonlari.py --channel chrome
"""
import argparse
import base64
import os
from pathlib import Path

from playwright.sync_api import sync_playwright

IMG = Path(__file__).resolve().parent.parent / 'sahne' / 'static' / 'sahne' / 'img'
ZEMIN = '#0c0a0d'
# (dosya, kenar px, logonun kenara oranı). Maskelenebilir simgede logo güvenli bölgede (ortadaki %80) kalır.
SIMGELER = [
    ('uygulama-192.png', 192, 0.72),
    ('uygulama-512.png', 512, 0.72),
    ('uygulama-maskable-512.png', 512, 0.56),
    ('apple-touch-icon.png', 180, 0.68),
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--channel', default='msedge' if os.name == 'nt' else 'chrome')
    args = ap.parse_args()
    svg = base64.b64encode((IMG / 'logo.svg').read_bytes()).decode()
    with sync_playwright() as p:
        tarayici = p.chromium.launch(channel=args.channel)
        for ad, kenar, oran in SIMGELER:
            sayfa = tarayici.new_page(viewport={'width': kenar, 'height': kenar})
            sayfa.set_content(
                f'<body style="margin:0;height:100vh;display:grid;place-items:center;background:{ZEMIN}">'
                f'<img src="data:image/svg+xml;base64,{svg}" style="width:{oran * 100:.0f}%"></body>'
            )
            sayfa.screenshot(path=str(IMG / ad))
            sayfa.close()
            print('yazıldı:', IMG / ad)
        tarayici.close()


if __name__ == '__main__':
    main()
