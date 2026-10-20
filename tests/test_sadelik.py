"""GR-05: daha sakin arayüz — her bilgi bir kez, görünüm başına tek pirinç düğme, Cinzel yalnızca hiyerarşide."""
import re
from pathlib import Path

import pytest
from django.conf import settings
from django.urls import reverse

SABLONLAR = Path(settings.BASE_DIR) / 'sahne' / 'templates'
CSS = (Path(settings.BASE_DIR) / 'sahne' / 'static' / 'sahne' / 'css' / 'style.css').read_text(encoding='utf-8')


def kural(secici):
    """style.css'te satır başında bu seçiciyle başlayan ilk kuralın gövdesi."""
    eslesme = re.search(rf'(?m)^{re.escape(secici)}\s*\{{([^}}]*)\}}', CSS)
    assert eslesme, f'{secici} kuralı yok'
    return eslesme.group(1)


def sayfa(c, ad, *args):
    yanit = c.get(reverse(ad, args=args))
    assert yanit.status_code == 200
    return yanit.content.decode()


def ana_icerik(html):
    return html.split('<main', 1)[1].split('</main>', 1)[0]


class TestHatirlatmaBirKez:
    """Yaklaşan provalar ekranda bir kez: zil her sayfada, panelde tek kart; açılış penceresi yok."""

    def test_acilis_penceresi_yok(self, oyuncu_c, prova):
        assert 'hatirlatmaModal' not in sayfa(oyuncu_c, 'sahne:dashboard')
        js = (Path(settings.BASE_DIR) / 'sahne' / 'static' / 'sahne' / 'js' / 'main.js').read_text(encoding='utf-8')
        assert 'otomatikHatirlatma' not in js and 'hatirlatmaModal' not in js

    def test_zil_yaklasan_provayi_listeler(self, oyuncu_c, prova):
        zil = sayfa(oyuncu_c, 'sahne:prova_listesi').split('class="sa-bildirim-liste"', 1)[1].split('id="bildirimIzin"', 1)[0]
        assert reverse('sahne:prova_detay', args=[prova.pk]) in zil and prova.baslik in zil

    def test_tarayici_bildirimi_verisi_kalir(self, oyuncu_c, prova):
        assert 'id="yaklasan-prova-veri"' in sayfa(oyuncu_c, 'sahne:dashboard')


class TestYaziSesleri:
    """Cinzel büyük harf yalnızca hiyerarşiyi işaretler; ikincil düğme, rozet, etiket, menü ve alt bilgi Inter'dir."""

    @pytest.mark.parametrize('secici', [
        '.btn', '.badge', '.sa-chip', '.form-label', '.sa-navbar .nav-link', 'footer.sa-footer',
        '.sa-yoklama-secenek label span', '.sa-diff-gap',
    ])
    def test_arayuz_metni_inter_ve_buyuk_harfsiz(self, secici):
        govde = kural(secici)
        assert 'var(--sa-ui)' in govde and 'uppercase' not in govde

    @pytest.mark.parametrize('secici', [
        '.navbar-brand', '.sa-overline', '.btn-gold, .btn-primary', '.sa-thead th', '.sa-cal-head',
    ])
    def test_hiyerarsi_cinzel_kalir(self, secici):
        assert 'var(--sa-engraved)' in kural(secici)

    def test_tek_rozet_kurali(self):
        # Eskiden ikinci bir .badge kuralı yazı boyutunu ezip duruyordu
        assert len(re.findall(r'(?m)^\.badge\s*\{', CSS)) == 1

    def test_ust_etiket_harf_araligi_daha_dar(self):
        aralik = re.search(r'letter-spacing:\s*([\d.]+)em', kural('.sa-overline')).group(1)
        assert float(aralik) <= 0.22

    def test_genis_ekran_menusunde_simge_yok(self):
        blok = CSS.split('/* Geniş ekran menüsü: yalnızca yazı */', 1)[1].split('\n}', 1)[0]
        assert '@media (min-width: 1200px)' in blok and '.sa-navbar .nav-link .bi' in blok and 'display: none' in blok


class TestSablonYorumu:
    def test_prova_formu_yorumu_metin_olarak_basmaz(self, yonetmen_c, senaryo):
        # Django'nun {# #} yorumu tek satırlıktır; satıra bölünürse sayfada düz metin olarak görünür
        html = yonetmen_c.get(reverse('sahne:prova_olustur')).content.decode()
        assert '{#' not in html and '#}' not in html

    def test_hicbir_sablonda_bolunmus_yorum_yok(self):
        bolunmus = [
            f'{yol.relative_to(SABLONLAR)}:{no}'
            for yol in SABLONLAR.rglob('*.html')
            for no, satir in enumerate(yol.read_text(encoding='utf-8').splitlines(), 1)
            if '{#' in satir and '#}' not in satir.split('{#', 1)[1]
        ]
        assert bolunmus == []
