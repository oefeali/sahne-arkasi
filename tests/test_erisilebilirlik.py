"""WCAG 2.2 AA: sayfaların HTML'inde ekran okuyucunun ihtiyaç duyduğu temel şeyler.

Tarayıcısız, yalnızca işlenmiş HTML üzerinde: görsellerde alt metin, düğme ve bağlantılarda erişilebilir ad,
form alanlarında etiket, sayfa başına benzersiz id.
"""
from html.parser import HTMLParser

import pytest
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
