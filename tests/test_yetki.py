"""Yetkilendirme: topluluklar arası yalıtım (IDOR) ve rol denetimleri."""
import pytest
from django.urls import reverse

from tests.conftest import istemci


# ---------------------------------------------------------------------------
# Topluluklar arası yalıtım
# ---------------------------------------------------------------------------
class TestYalitim:
    """Başka topluluğun hiçbir kaydı — okuma, düzenleme, silme — erişilebilir olmamalı."""

    @pytest.mark.parametrize('ad, anahtar', [
        ('sahne:senaryo_detay', 'senaryo'),
        ('sahne:senaryo_duzenle', 'senaryo'),
        ('sahne:senaryo_sil', 'senaryo'),
        ('sahne:senaryo_surumler', 'senaryo'),
        ('sahne:senaryo_repliklerim', 'senaryo'),
        ('sahne:senaryo_dosya', 'senaryo'),
        ('sahne:prova_detay', 'prova'),
        ('sahne:prova_duzenle', 'prova'),
        ('sahne:prova_sil', 'prova'),
        ('sahne:karakter_detay', 'karakter'),
        ('sahne:karakter_duzenle', 'karakter'),
        ('sahne:karakter_sil', 'karakter'),
        ('sahne:duyuru_duzenle', 'duyuru'),
        ('sahne:duyuru_sil', 'duyuru'),
        ('sahne:gorev_duzenle', 'gorev'),
        ('sahne:gorev_sil', 'gorev'),
    ])
    def test_yabanci_topluluk_kaydi_404(self, yonetmen_c, diger, ad, anahtar):
        yanit = yonetmen_c.get(reverse(ad, args=[diger[anahtar].pk]))
        assert yanit.status_code == 404

    def test_yabanci_topluluk_post_islemleri_404(self, yonetmen_c, diger):
        cevaplar = [
            yonetmen_c.post(reverse('sahne:not_ekle', args=[diger['karakter'].pk]), {'icerik': 'x'}),
            yonetmen_c.post(reverse('sahne:yoklama_ver', args=[diger['prova'].pk]), {'durum': 'evet'}),
            yonetmen_c.post(reverse('sahne:gorev_durum', args=[diger['gorev'].pk]), {'durum': 'tamam'}),
            yonetmen_c.post(reverse('sahne:senaryo_sil', args=[diger['senaryo'].pk])),
        ]
        assert all(c.status_code == 404 for c in cevaplar)
        diger['senaryo'].refresh_from_db()  # silinmemiş olmalı

    def test_yabanci_topluluk_surum_ve_diff_404(self, yonetmen_c, diger):
        surum = diger['senaryo'].surumler.first()
        senaryo = diger['senaryo']
        for ad, args in [
            ('sahne:senaryo_diff', [senaryo.pk, surum.pk, surum.pk]),
            ('sahne:senaryo_surum_dosya', [senaryo.pk, surum.pk]),
            ('sahne:senaryo_surum_geri_yukle', [senaryo.pk, surum.pk]),
        ]:
            assert yonetmen_c.get(reverse(ad, args=args)).status_code == 404

    def test_kendi_senaryosu_ile_baska_topluluk_surumu_karistirilamaz(
        self, yonetmen_c, senaryo, diger
    ):
        yabanci_surum = diger['senaryo'].surumler.first()
        yanit = yonetmen_c.get(
            reverse('sahne:senaryo_diff', args=[senaryo.pk, yabanci_surum.pk, yabanci_surum.pk])
        )
        assert yanit.status_code == 404

    def test_listeler_baska_topluluk_icerigi_gostermez(self, yonetmen_c, senaryo, diger):
        for ad in ['sahne:senaryo_listesi', 'sahne:prova_listesi', 'sahne:duyuru_listesi',
                   'sahne:karakter_agaci', 'sahne:gorev_panosu', 'sahne:dashboard']:
            govde = yonetmen_c.get(reverse(ad)).content.decode()
            for gizli in ('Gizli Oyun', 'Gizli prova', 'Gizli duyuru', 'Gizli görev', 'Gizli Karakter'):
                assert gizli not in govde, f'{ad}: {gizli}'

    def test_takvim_baska_topluluk_provasi_gostermez(self, yonetmen_c, diger):
        p = diger['prova']
        yanit = yonetmen_c.get(reverse('sahne:prova_takvim'), {'yil': p.tarih.year, 'ay': p.tarih.month})
        assert 'Gizli prova' not in yanit.content.decode()
        assert yanit.status_code == 200

    def test_karakter_formunda_baska_topluluk_senaryosu_secilemez(self, yonetmen_c, diger):
        yanit = yonetmen_c.post(reverse('sahne:karakter_olustur'), {
            'ad': 'Sızıntı', 'senaryo': diger['senaryo'].pk,
        })
        assert yanit.status_code == 200  # form hatası, kayıt yok
        assert not diger['senaryo'].karakterler.filter(ad='Sızıntı').exists()

    def test_prova_formunda_baska_topluluk_uyesi_katilimci_olamaz(self, yonetmen_c, diger):
        yanit = yonetmen_c.post(reverse('sahne:prova_olustur'), {
            'baslik': 'X', 'tarih': '2099-01-01', 'saat': '10:00',
            'katilimcilar': [diger['oyuncu'].pk],
        })
        assert yanit.status_code == 200
        assert 'katilimcilar' in yanit.context['form'].errors

    def test_uye_rol_ve_cikar_yalnizca_kendi_topluluk_uyeliklerinde(self, yonetmen_c, diger):
        uyelik = diger['oyuncu'].uyelikler.first()
        assert yonetmen_c.post(reverse('sahne:uye_rol', args=[uyelik.pk]), {'rol': 'yonetmen'}).status_code == 404
        assert yonetmen_c.post(reverse('sahne:uye_cikar', args=[uyelik.pk])).status_code == 404
        uyelik.refresh_from_db()
        assert uyelik.rol == 'oyuncu'


# ---------------------------------------------------------------------------
# Oturum ve üyelik durumu
# ---------------------------------------------------------------------------
KORUMALI = [
    'sahne:dashboard', 'sahne:prova_takvim', 'sahne:prova_listesi', 'sahne:prova_olustur',
    'sahne:senaryo_listesi', 'sahne:senaryo_olustur', 'sahne:karakter_agaci',
    'sahne:duyuru_listesi', 'sahne:gorev_panosu', 'sahne:topluluk_ayarlar', 'sahne:profil',
    'sahne:sohbet', 'sahne:sohbet_yeni',
]


class TestOturum:
    @pytest.mark.parametrize('ad', KORUMALI)
    def test_anonim_kullanici_girise_yonlendirilir(self, client, db, ad):
        yanit = client.get(reverse(ad))
        assert yanit.status_code == 302
        assert reverse('sahne:giris') in yanit['Location']

    @pytest.mark.parametrize('ad', [
        'sahne:dashboard', 'sahne:prova_takvim', 'sahne:senaryo_listesi',
        'sahne:karakter_agaci', 'sahne:gorev_panosu', 'sahne:prova_olustur',
    ])
    def test_toplulugu_olmayan_kullanici_baslangica_yonlendirilir(self, yabanci, ad):
        yanit = istemci(yabanci).get(reverse(ad))
        assert yanit.status_code == 302
        assert yanit['Location'] == reverse('sahne:topluluk_baslangic')


# ---------------------------------------------------------------------------
# Rol denetimleri
# ---------------------------------------------------------------------------
YONETMEN_SAYFALARI = [
    ('sahne:prova_olustur', []), ('sahne:senaryo_olustur', []),
    ('sahne:duyuru_olustur', []), ('sahne:karakter_olustur', []),
    ('sahne:gorev_olustur', []),
]


class TestRoller:
    @pytest.mark.parametrize('ad, args', YONETMEN_SAYFALARI)
    def test_oyuncu_yonetmen_sayfalarina_giremez(self, oyuncu_c, ad, args):
        yanit = oyuncu_c.get(reverse(ad, args=args))
        assert yanit.status_code == 302
        assert yanit['Location'] == reverse('sahne:dashboard')

    @pytest.mark.parametrize('ad, args', YONETMEN_SAYFALARI)
    def test_teknik_ekip_yonetmen_sayfalarina_giremez(self, teknik, ad, args):
        yanit = istemci(teknik).get(reverse(ad, args=args))
        assert yanit.status_code == 302

    @pytest.mark.parametrize('ad', [
        'sahne:prova_duzenle', 'sahne:prova_sil',
    ])
    def test_oyuncu_prova_duzenleyemez_silemez(self, oyuncu_c, prova, ad):
        yanit = oyuncu_c.post(reverse(ad, args=[prova.pk]))
        assert yanit.status_code == 302
        prova.refresh_from_db()

    def test_oyuncu_senaryo_yukleyemez(self, oyuncu_c, topluluk):
        yanit = oyuncu_c.post(reverse('sahne:senaryo_olustur'), {'baslik': 'Hile', 'versiyon': '1.0'})
        assert yanit.status_code == 302
        assert not topluluk.senaryolar.filter(baslik='Hile').exists()

    def test_oyuncu_baskasinin_provasini_goremez(self, oyuncu2, prova):
        # oyuncu2 kadroda değil: kaydın varlığı bile sızmaz
        assert istemci(oyuncu2).get(reverse('sahne:prova_detay', args=[prova.pk])).status_code == 404

    def test_oyuncu_yalnizca_kendi_provalarini_listeler(self, oyuncu2, prova):
        govde = istemci(oyuncu2).get(reverse('sahne:prova_listesi')).content.decode()
        assert prova.baslik not in govde

    def test_yonetmen_tum_provalari_gorur(self, yonetmen_c, prova):
        assert prova.baslik in yonetmen_c.get(reverse('sahne:prova_listesi')).content.decode()

    def test_topluluk_ayarlarinda_oyuncu_yonetim_kontrolu_gormez(self, oyuncu_c, topluluk):
        govde = oyuncu_c.get(reverse('sahne:topluluk_ayarlar')).content.decode()
        assert topluluk.davet_kodu not in govde

    def test_topluluk_ayarlarinda_yonetmen_davet_kodunu_gorur(self, yonetmen_c, topluluk):
        assert topluluk.davet_kodu in yonetmen_c.get(reverse('sahne:topluluk_ayarlar')).content.decode()

    def test_oyuncu_topluluk_ayarlarini_post_edemez(self, oyuncu_c, topluluk):
        oyuncu_c.post(reverse('sahne:topluluk_ayarlar'), {'ad': 'Ele geçirildi'})
        topluluk.refresh_from_db()
        assert topluluk.ad == 'Kandil Sahne'
