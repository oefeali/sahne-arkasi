"""WCAG 2.2 AA: sayfaların HTML'inde ekran okuyucunun ihtiyaç duyduğu temel şeyler.

Tarayıcısız, yalnızca işlenmiş HTML üzerinde: görsellerde alt metin, düğme ve bağlantılarda erişilebilir ad,
form alanlarında etiket, sayfa başına benzersiz id; style.css'teki metin renklerinin kontrastı.
"""
import re
from html.parser import HTMLParser

import pytest
from django.conf import settings
from django.test import Client
from django.urls import reverse

from tests.conftest import istemci

ETIKETSIZ_INPUT = {'hidden', 'submit', 'button', 'reset', 'image'}


class Denetci(HTMLParser):
    def __init__(self):
        super().__init__()
        self.sorunlar = []
        self.idler = []
        self.etiket_hedefleri = set()
        self.alanlar = []  # (açıklama, id, adı var mı, bir <label> içinde mi)
        self.yigin = []  # açık düğme/bağlantılar: [etiket, açıklama, metin parçaları]
        self.label_derinligi = 0

    def handle_starttag(self, etiket, nitelikler):
        n = dict(nitelikler)
        if n.get('id'):
            self.idler.append(n['id'])
        adli = bool(n.get('aria-label') or n.get('aria-labelledby') or n.get('title'))
        if etiket == 'img' and 'alt' not in n:
            self.sorunlar.append(f'alt metni yok: <img src="{n.get("src")}">')
        if etiket == 'img' and n.get('alt') and self.yigin:
            self.yigin[-1][2].append(n['alt'])
        if etiket == 'label':
            self.label_derinligi += 1
            if n.get('for'):
                self.etiket_hedefleri.add(n['for'])
        if etiket in ('a', 'button'):
            self.yigin.append([etiket, f'<{etiket} {n.get("href") or n.get("class") or ""}>', ['x'] if adli else []])
        if etiket in ('select', 'textarea') or (etiket == 'input' and n.get('type', 'text') not in ETIKETSIZ_INPUT):
            self.alanlar.append((f'<{etiket} name="{n.get("name")}">', n.get('id'), adli, self.label_derinligi > 0))

    def handle_endtag(self, etiket):
        if etiket == 'label':
            self.label_derinligi = max(0, self.label_derinligi - 1)
        if self.yigin and self.yigin[-1][0] == etiket:
            _, aciklama, metin = self.yigin.pop()
            if not ''.join(metin).strip():
                self.sorunlar.append(f'erişilebilir adı yok: {aciklama}')

    def handle_data(self, veri):
        if self.yigin:
            self.yigin[-1][2].append(veri)

    def denetle(self, html):
        self.feed(html)
        self.close()
        for aciklama, alan_id, adli, label_icinde in self.alanlar:
            if not (adli or label_icinde or (alan_id and alan_id in self.etiket_hedefleri)):
                self.sorunlar.append(f'etiketi yok: {aciklama}')
        tekrar = sorted({i for i in self.idler if self.idler.count(i) > 1})
        if tekrar:
            self.sorunlar.append(f'tekrarlanan id: {tekrar}')
        return self.sorunlar


def sorunlar(yanit):
    assert yanit.status_code == 200
    return Denetci().denetle(yanit.content.decode())


@pytest.mark.parametrize('ad', ['anasayfa', 'giris', 'kayit', 'parola_sifirla', 'gizlilik', 'hakkinda', 'cevrimdisi'])
def test_herkese_acik_sayfalar(db, ad):
    assert sorunlar(Client().get(reverse(f'sahne:{ad}'))) == []


@pytest.mark.parametrize('ad', [
    'dashboard', 'prova_takvim', 'prova_listesi', 'prova_olustur', 'senaryo_listesi', 'senaryo_olustur',
    'karakter_agaci', 'karakter_olustur', 'duyuru_listesi', 'duyuru_olustur', 'gorev_panosu', 'gorev_olustur',
    'sohbet', 'profil', 'topluluk_ayarlar',
])
def test_yonetmen_sayfalari(yonetmen_c, prova, karakter, duyuru, gorev, ad):
    assert sorunlar(yonetmen_c.get(reverse(f'sahne:{ad}'))) == []


@pytest.mark.parametrize('ad', [
    'prova_detay', 'prova_duzenle', 'senaryo_detay', 'senaryo_duzenle', 'senaryo_surumler',
    'karakter_detay', 'karakter_duzenle', 'duyuru_duzenle', 'gorev_duzenle',
])
def test_kayit_sayfalari(yonetmen_c, prova, senaryo, karakter, duyuru, gorev, ad):
    kayit = {'prova': prova, 'senaryo': senaryo, 'karakter': karakter, 'duyuru': duyuru, 'gorev': gorev}
    pk = kayit[next(k for k in kayit if ad.startswith(k))].pk
    assert sorunlar(yonetmen_c.get(reverse(f'sahne:{ad}', args=[pk]))) == []


def test_oyuncunun_paneli(oyuncu, prova, karakter):
    assert sorunlar(istemci(oyuncu).get(reverse('sahne:dashboard'))) == []


class TestDenetci:
    """Denetçinin kendisi gerçekten yakalıyor mu."""

    def test_eksikleri_bulur(self):
        html = (
            '<img src="a.png"><a href="/x"><i class="bi bi-x"></i></a><button></button>'
            '<input name="ad"><select name="s"></select><p id="a"></p><p id="a"></p>'
        )
        assert len(Denetci().denetle(html)) == 6

    def test_dogru_isaretlemeyi_gecirir(self):
        html = (
            '<img src="a.png" alt=""><a href="/x" aria-label="Kapat"><i></i></a><a href="/y"><img alt="Logo"></a>'
            '<label for="ad">Ad</label><input id="ad" name="ad"><label>Rol <select name="r"></select></label>'
            '<input type="hidden" name="csrf"><textarea aria-label="Mesaj"></textarea><button>Gönder</button>'
        )
        assert Denetci().denetle(html) == []


# ---------------------------------------------------------------------------
# Metin kontrastı (WCAG 1.4.3, en az 4.5:1): style.css'teki metin renkleri koyu yüzeylerin hepsinde
# ---------------------------------------------------------------------------
CSS = (settings.BASE_DIR / 'sahne' / 'static' / 'sahne' / 'css' / 'style.css').read_text(encoding='utf-8')
YUZEYLER = ('--sa-bg', '--sa-surface', '--sa-surface-2')
METIN_KURALLARI = (
    '.text-muted, .text-secondary', '.text-gold', '.text-crimson', '.btn-crimson',
    '.form-control::placeholder', '.form-text', '.sa-diff-eq', '.sa-empty',
    '.sa-durum-evet', '.sa-durum-belki', '.sa-durum-hayir',
)


def _rgb(deger, zemin=None):
    """'#rrggbb', 'var(--x)' ya da 'rgba(r, g, b, a)' → (r, g, b); saydam renk zeminle karıştırılır."""
    deger = deger.replace('!important', '').strip()
    if deger.startswith('var('):
        return _rgb(re.search(rf'{re.escape(deger[4:-1])}:\s*([^;]+);', CSS).group(1), zemin)
    if deger.startswith('#'):
        return tuple(int(deger[i:i + 2], 16) for i in (1, 3, 5))
    *renk, alfa = (float(x) for x in re.findall(r'[\d.]+', deger))
    return tuple(alfa * r + (1 - alfa) * z for r, z in zip(renk, zemin, strict=True))


def _kontrast(a, b):
    def parlaklik(rgb):
        k = [x / 255 for x in rgb]
        k = [x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4 for x in k]
        return 0.2126 * k[0] + 0.7152 * k[1] + 0.0722 * k[2]
    a, b = sorted((parlaklik(a), parlaklik(b)), reverse=True)
    return (a + 0.05) / (b + 0.05)


@pytest.mark.parametrize('secici', METIN_KURALLARI)
def test_metin_rengi_yeterli_kontrastta(secici):
    govde = re.search(rf'(?m)^{re.escape(secici)}\s*\{{([^}}]*)\}}', CSS).group(1)
    renk = re.search(r'(?<![-\w])color:\s*([^;]+);', govde).group(1)
    for yuzey in YUZEYLER:
        zemin = _rgb(f'var({yuzey})')
        assert _kontrast(_rgb(renk, zemin), zemin) >= 4.5, f'{secici} {yuzey} üzerinde okunmuyor'


def test_kontrast_hesabi():
    assert round(_kontrast((0, 0, 0), (255, 255, 255)), 1) == 21.0
    assert _rgb('rgba(255, 255, 255, 0.5)', (0, 0, 0)) == (127.5, 127.5, 127.5)


# Odak görünürlüğü (WCAG 2.4.7): clip-path dış çizgiyi (outline) keser; pahlı, odaklanabilen öğe odakta pahını bırakmalı
ODAKLANMAYAN_PAHLILAR = {'.sa-step'}   # anasayfadaki adım numaraları: <div>, odak almaz


def test_pahli_ogenin_odak_halkasi_kesilmez():
    pahlilar = {
        s.strip()
        for m in re.finditer(r'(?m)^([^{}@/\n][^{}\n]*)\{([^}]*)\}', CSS) if 'clip-path: polygon' in m.group(2)
        for s in m.group(1).split(',')
    }
    pahsiz_odak = {
        s.strip()
        for m in re.finditer(r'(?m)^([^{}\n]*:focus-visible[^{}\n]*)\{([^}]*)\}', CSS) if 'clip-path: none' in m.group(2)
        for s in m.group(1).split(',')
    }
    assert pahlilar, 'pahlı öğe bulunamadı: düzenli ifade CSS ile uyuşmuyor'
    eksik = {s for s in pahlilar - ODAKLANMAYAN_PAHLILAR if f'{s}:focus-visible' not in pahsiz_odak}
    assert eksik == set()
