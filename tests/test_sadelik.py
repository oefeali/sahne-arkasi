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


def prova_ekle(prova, gun, baslik):
    """Aynı kadroyla, `gun` gün sonra başka bir prova."""
    from datetime import timedelta

    from sahne.models import Prova

    yeni = Prova.objects.create(
        topluluk=prova.topluluk, baslik=baslik, tarih=prova.tarih + timedelta(days=gun),
        saat=prova.saat, yer='Stüdyo', olusturan=prova.olusturan,
    )
    yeni.katilimcilar.set(prova.katilimcilar.all())
    return yeni


class TestPanel:
    """Panel: tek pirinç düğme, istatistik kartları yerine özet satırı, sıradaki prova tek kartta."""

    def test_yonetmenin_tek_pirinc_dugmesi(self, yonetmen_c, prova):
        govde = ana_icerik(sayfa(yonetmen_c, 'sahne:dashboard'))
        assert govde.count('btn-gold') == 1 and reverse('sahne:prova_olustur') in govde

    def test_bos_panelde_de_tek_pirinc_dugme(self, yonetmen_c):
        assert ana_icerik(sayfa(yonetmen_c, 'sahne:dashboard')).count('btn-gold') == 1

    def test_olusturma_eylemleri_kullanici_menusunde(self, yonetmen_c, prova):
        html = sayfa(yonetmen_c, 'sahne:dashboard')
        for ad in ('sahne:senaryo_olustur', 'sahne:duyuru_olustur', 'sahne:gorev_olustur'):
            assert reverse(ad) in html and reverse(ad) not in ana_icerik(html)

    def test_istatistik_kartlari_yerine_ozet_satiri(self, yonetmen_c, prova):
        html = sayfa(yonetmen_c, 'sahne:dashboard')
        assert 'sa-stat' not in html
        ozet = html.split('aria-label="Topluluk özeti"', 1)[1].split('</nav>', 1)[0]
        for ad in ('sahne:senaryo_listesi', 'sahne:karakter_agaci', 'sahne:topluluk_ayarlar'):
            assert f'href="{reverse(ad)}"' in ozet
        # Yaklaşan provaların sayısı bir kez: listenin altındaki bağlantıda
        assert f'href="{reverse("sahne:prova_listesi")}" class="btn btn-text mt-1">Tüm provalar (1)' in html

    def test_hatirlatma_kutusu_yok_tek_geri_sayim(self, oyuncu_c, prova):
        prova_ekle(prova, 1, 'İkinci prova')
        govde = ana_icerik(sayfa(oyuncu_c, 'sahne:dashboard'))
        assert 'sa-alert-reminder' not in govde and 'sa-alert-bilgi' not in govde
        assert govde.count('data-prova-baslangic') == 1 and 'Sıradaki prova' in govde

    def test_oyuncuya_yalnizca_yanitsiz_provada_isaret(self, oyuncu_c, oyuncu, prova):
        from sahne.models import Yoklama

        yanitli = prova_ekle(prova, 1, 'Yanıtlı prova')
        Yoklama.objects.create(prova=yanitli, kullanici=oyuncu, durum=Yoklama.EVET)
        prova_ekle(prova, 2, 'Yanıtsız prova')
        govde = ana_icerik(sayfa(oyuncu_c, 'sahne:dashboard'))
        assert 'Yanıt ver' in govde                          # sıradaki (yanıtsız) prova kartı
        assert govde.count('Yanıt bekliyor') == 1            # yalnızca yanıtsız satır
        assert '2 yanıt bekleniyor' in govde                 # bölüm başlığındaki sayı
        assert '<span class="badge' not in govde


class TestProvalar:
    """Prova listesi ve sayfası: rozet ve geri sayım kalabalığı yok; oyuncunun yanıtı en üstte."""

    def test_liste_satirlari_sade(self, yonetmen_c, prova, gecmis_prova):
        govde = ana_icerik(sayfa(yonetmen_c, 'sahne:prova_listesi'))
        assert '<span class="badge' not in govde and 'data-prova-baslangic' not in govde
        assert 'sa-avatar' not in govde and '1 kişi' in govde
        assert 'id="gecmis"' in govde and govde.count('btn-gold') == 1

    def test_oyuncu_yaniti_aciklamadan_ve_kadrodan_once(self, oyuncu_c, oyuncu, prova):
        prova.aciklama = 'Metinlerle gelin.'
        prova.save()
        govde = ana_icerik(sayfa(oyuncu_c, 'sahne:prova_detay', prova.pk))
        yanit = govde.index(reverse('sahne:yoklama_ver', args=[prova.pk]))
        assert yanit < govde.index('Metinlerle gelin.') < govde.index('id="kadroBaslik"')
        # Seçili seçenek yanıtı gösterir; ayrı "mevcut yanıt" rozeti, çipler, @kullanıcı adı yok
        assert 'Mevcut yanıtın' not in govde and 'sa-chip' not in govde and '<span class="badge' not in govde
        assert f'@{oyuncu.username}' not in govde and govde.count('data-prova-baslangic') == 1

    def test_yonetmen_ozeti_tek_satir_eylemler_sessiz(self, yonetmen_c, prova):
        govde = ana_icerik(sayfa(yonetmen_c, 'sahne:prova_detay', prova.pk))
        assert '0 katılıyor · 0 belki · 0 katılamıyor · 1 bekleniyor' in govde
        assert reverse('sahne:prova_duzenle', args=[prova.pk]) in govde
        assert reverse('sahne:prova_sil', args=[prova.pk]) in govde and 'btn-gold' not in govde

    def test_formda_ek_alanlar_acilir_bolumde(self, yonetmen_c, prova):
        bos = sayfa(yonetmen_c, 'sahne:prova_olustur')
        assert '<details class="sa-daha mb-3">' in bos and 'Daha fazla seçenek' in bos
        prova.aciklama = 'Not'
        prova.save()
        assert '<details class="sa-daha mb-3" open>' in sayfa(yonetmen_c, 'sahne:prova_duzenle', prova.pk)

    def test_form_hatasi_kapali_bolumde_kalmaz(self, yonetmen_c, senaryo):
        html = yonetmen_c.post(reverse('sahne:prova_olustur'), {'tekrar_hafta': 'abc'}).content.decode()
        assert '<details class="sa-daha mb-3" open>' in html

    def test_takvim_lejanti_cip_degil(self, yonetmen_c, prova):
        govde = ana_icerik(sayfa(yonetmen_c, 'sahne:prova_takvim'))
        assert 'sa-chip' not in govde and 'sa-lejant' in govde and govde.count('btn-gold') == 1


class TestSenaryolar:
    """Senaryo sayfaları: kart başına tek bağlantı, tek belirgin eylem, kısa yardım metinleri."""

    def test_liste_karti_tek_baglanti(self, yonetmen_c, senaryo):
        govde = ana_icerik(sayfa(yonetmen_c, 'sahne:senaryo_listesi'))
        assert 'stretched-link' in govde and 'sa-avatar' not in govde and 'sa-chip' not in govde
        assert '>Oku' not in govde and 'v1.0 · 0 karakter' in govde

    def test_detayda_ikincil_eylemler_metin_baglantisi(self, yonetmen_c, senaryo):
        govde = ana_icerik(sayfa(yonetmen_c, 'sahne:senaryo_detay', senaryo.pk))
        for ad in ('sahne:senaryo_surumler', 'sahne:senaryo_duzenle', 'sahne:senaryo_sil'):
            assert f'href="{reverse(ad, args=[senaryo.pk])}" class="small' in govde
        assert 'btn-ghost' not in govde and govde.count('btn-outline-gold') == 1

    def test_repliklerim_sayilari_tek_satir(self, yonetmen_c, senaryo):
        govde = ana_icerik(sayfa(yonetmen_c, 'sahne:senaryo_repliklerim', senaryo.pk))
        assert 'sa-chip' not in govde and 'Sağdan' not in govde and 'Listeden' in govde

    def test_surumlerde_rozet_ve_uzun_aciklama_yok(self, yonetmen_c, senaryo):
        govde = ana_icerik(sayfa(yonetmen_c, 'sahne:senaryo_surumler', senaryo.pk))
        assert '<span class="badge' not in govde and 'anlık görüntüsüdür' not in govde and 'güncel' in govde


class TestKarakterler:
    """Karakter ağacı ve sayfası: açıklama paragrafı, sıfır not çipleri ve hep açık form yok."""

    def test_agacta_tek_dugme_ve_sifir_not_cipi_yok(self, oyuncu_c, karakter):
        govde = ana_icerik(sayfa(oyuncu_c, 'sahne:karakter_agaci'))
        assert 'kümelerine' not in govde and 'id="dallariDegistir"' in govde and 'dallariAc' not in govde
        assert 'sa-chip' not in govde and ' not<' not in govde

    def test_agacta_not_sayisi_yalniz_varsa(self, oyuncu_c, oyuncu, karakter):
        from sahne.models import KarakterNotu

        KarakterNotu.objects.create(karakter=karakter, yazar=oyuncu, icerik='Motivasyon', paylasimli=True)
        assert '1 not' in ana_icerik(sayfa(oyuncu_c, 'sahne:karakter_agaci'))

    def test_betik_tek_dugmeyle_daraltir_acar(self):
        js = (Path(settings.BASE_DIR) / 'sahne' / 'static' / 'sahne' / 'js' / 'main.js').read_text(encoding='utf-8')
        assert "getElementById('dallariDegistir')" in js and 'dallariAc' not in js

    def test_not_formu_acilir_bolumde(self, oyuncu_c, oyuncu, karakter):
        from sahne.models import KarakterNotu

        bos = ana_icerik(sayfa(oyuncu_c, 'sahne:karakter_detay', karakter.pk))
        assert '<details class="sa-daha mb-4" open>' in bos     # henüz not yok: form açık
        assert 'sa-avatar-xl' not in bos and 'sa-chip' not in bos and 'Notlar (0)' in bos
        KarakterNotu.objects.create(karakter=karakter, yazar=oyuncu, icerik='Motivasyon', paylasimli=True)
        dolu = ana_icerik(sayfa(oyuncu_c, 'sahne:karakter_detay', karakter.pk))
        assert '<details class="sa-daha mb-4">' in dolu and 'Notlar (1)' in dolu


class TestGorevler:
    """Görev panosu: kartta tek sonraki adım; diğer taşımalar, düzenle ve sil "⋯" altında."""

    def kart(self, c, gorev):
        govde = ana_icerik(sayfa(c, 'sahne:gorev_panosu'))
        return govde.split(f'id="gorev-{gorev.pk}"', 1)[1].split('<!-- /gorev -->', 1)[0]

    def test_tek_sonraki_adim_digerleri_menude(self, yonetmen_c, gorev):
        on, menu = self.kart(yonetmen_c, gorev).split('<details', 1)
        assert on.count('name="durum"') == 1 and 'value="devam"' in on
        assert 'value="tamam"' in menu and 'value="yapilacak"' not in menu
        assert reverse('sahne:gorev_duzenle', args=[gorev.pk]) in menu
        assert reverse('sahne:gorev_sil', args=[gorev.pk]) in menu

    def test_tamamlanan_gorev_yeniden_acilir(self, yonetmen_c, gorev):
        gorev.durum = gorev.TAMAM
        gorev.save()
        on = self.kart(yonetmen_c, gorev).split('<details', 1)[0]
        assert 'value="yapilacak"' in on and 'Yeniden aç' in on

    def test_kategori_rozet_degil_suzgec_tek_sira(self, yonetmen_c, gorev):
        govde = ana_icerik(sayfa(yonetmen_c, 'sahne:gorev_panosu'))
        assert '<span class="badge' not in govde and 'Dekor' in govde
        suzgec = govde.split('aria-label="Görev süzgeci"', 1)[1].split('</nav>', 1)[0]
        assert 'Benimkiler' in suzgec and 'btn' not in suzgec

    def test_atanan_kisi_de_tasiyabilir_duzenleyemez(self, gorev, teknik):
        from tests.conftest import istemci

        kart = self.kart(istemci(teknik), gorev)
        assert 'name="durum"' in kart and reverse('sahne:gorev_duzenle', args=[gorev.pk]) not in kart


class TestDigerSayfalar:
    """Başlığı tekrarlayan üst etiketler, ayrı ayrı kartlar ve çift düğmeler yok."""

    @pytest.mark.parametrize('ad', [
        'sahne:prova_listesi', 'sahne:senaryo_listesi', 'sahne:karakter_agaci', 'sahne:gorev_panosu',
        'sahne:duyuru_listesi', 'sahne:sohbet', 'sahne:profil', 'sahne:topluluk_ayarlar',
    ])
    def test_sayfa_basligi_ust_etiketsiz(self, yonetmen_c, ad):
        assert 'sa-overline' not in ana_icerik(sayfa(yonetmen_c, ad))

    def test_profilde_hesap_islemleri_tek_kartta(self, oyuncu_c):
        govde = ana_icerik(sayfa(oyuncu_c, 'sahne:profil'))
        hesap = govde.split('id="hesapBaslik"', 1)[1].split('</section>', 1)[0]
        assert reverse('sahne:parola_degistir') in hesap and reverse('sahne:hesap_sil') in hesap
        assert 'Güvenlik' not in govde

    def test_toplulukta_duzenleme_ve_ayrilma_acilir_bolumde(self, yonetmen_c):
        govde = ana_icerik(sayfa(yonetmen_c, 'sahne:topluluk_ayarlar'))
        assert govde.count('<details class="sa-daha') == 2
        ayril = govde.split('Topluluktan ayrıl</summary>', 1)[1].split('</details>', 1)[0]
        assert reverse('sahne:topluluk_ayril') in ayril
        assert 'class="sa-kod"' in govde                     # davet kodu açıkta kalır

    def test_anasayfa_girisi_yalniz_ust_cubukta(self, client, db):
        assert client.get(reverse('sahne:anasayfa')).content.decode().count(f'href="{reverse("sahne:giris")}"') == 1

    @pytest.mark.parametrize('ad', ['sahne:giris', 'sahne:kayit'])
    def test_giris_kayit_sade(self, client, db, ad):
        govde = ana_icerik(sayfa(client, ad))
        assert 'sa-overline' not in govde and 'sa-divider' not in govde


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

    def test_telefonda_sessiz_eylemler_de_44px(self):
        # Metin düğmeleri, metin bağlantıları, ajanda provaları, ağaç başlıkları ve sohbetteki sil simgesi
        blok = CSS.split('/* Dokunma hedefleri ≥ 44 px */', 1)[1].split('\n}', 1)[0]
        for secici in ('.sa-dokun', '.sa-satir-kart', '.sa-tree-root', '.sa-dal-baslik', '.sa-mesaj-sil'):
            assert secici in blok
        dar = CSS.split('@media (max-width: 575.98px) {\n    .btn-sm', 1)[1].split('\n}', 1)[0]
        assert '.btn-text { min-height: 44px' in dar
        ajanda = CSS.split('/* Takvim: mobil ajanda görünümü', 1)[1].split('\n}', 1)[0]
        assert 'min-height: 44px' in ajanda.split('.sa-cal-event {', 1)[1].split('}', 1)[0]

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
