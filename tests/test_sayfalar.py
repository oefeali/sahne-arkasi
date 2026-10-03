"""Genel sayfalar, hata sayfaları, güvenlik başlıkları, bağlam işlemcileri ve tüm ekranlar için duman testi."""
from datetime import time, timedelta

import pytest
from django.contrib.auth.models import User
from django.template import loader
from django.test import RequestFactory
from django.urls import reverse
from django.utils import timezone

from sahne import context_processors
from sahne.models import Prova
from sahne.views import sayfalar
from tests.conftest import istemci


class TestGenel:
    def test_anasayfa_anonim(self, client, db):
        yanit = client.get(reverse('sahne:anasayfa'))
        assert yanit.status_code == 200
        govde = yanit.content.decode()
        assert 'index, follow' in govde                     # arama motorlarına açık
        assert 'Örnek görünüm' in govde                      # sahte veri "canlı" gibi sunulmaz
        assert 'Ebru' not in govde and 'Yenilikçi' not in govde

    def test_anasayfa_giris_yapmisi_panele_yonlendirir(self, yonetmen_c):
        assert yonetmen_c.get(reverse('sahne:anasayfa')).status_code == 302

    @pytest.mark.parametrize('ad', ['sahne:gizlilik', 'sahne:hakkinda', 'sahne:giris', 'sahne:kayit',
                                    'sahne:parola_sifirla', 'sahne:parola_sifirla_gonderildi',
                                    'sahne:parola_sifirla_bitti'])
    def test_herkese_acik_sayfalar(self, client, db, ad):
        assert client.get(reverse(ad)).status_code == 200

    def test_app_sayfalari_arama_motorlarina_kapali(self, yonetmen_c):
        assert 'noindex' in yonetmen_c.get(reverse('sahne:dashboard')).content.decode()

    def test_saglik_denetimi(self, client, db):
        yanit = client.get(reverse('sahne:saglik'))
        assert yanit.status_code == 200 and yanit.json() == {'durum': 'ok'}

    def test_saglik_denetimi_veritabani_hatasinda_503(self, client, db, monkeypatch):
        from django.db import connection

        def patla(*a, **k):
            raise RuntimeError('db yok')
        monkeypatch.setattr(connection, 'cursor', patla)
        try:
            assert client.get(reverse('sahne:saglik')).status_code == 503
        finally:
            monkeypatch.undo()   # test sonu veritabanı temizliği gerçek imleci kullanır

    def test_gizlilik_sayfasi_site_bilgilerini_gosterir(self, client, db, settings):
        settings.SITE_SORUMLU = 'Örnek Kulüp'
        settings.SITE_ILETISIM_EPOSTA = 'iletisim@ornek.test'
        govde = client.get(reverse('sahne:gizlilik')).content.decode()
        assert 'Örnek Kulüp' in govde and 'iletisim@ornek.test' in govde
        assert 'KVKK' in govde

    def test_github_baglantisi_ayara_bagli(self, client, db, settings):
        settings.SITE_GITHUB_URL = 'https://github.com/ornek/sahne-arkasi'
        assert 'github.com/ornek/sahne-arkasi' in client.get(reverse('sahne:hakkinda')).content.decode()
        settings.SITE_GITHUB_URL = ''
        assert 'github.com' not in client.get(reverse('sahne:hakkinda')).content.decode()


class TestHataSayfalari:
    def test_404_ozel_sayfa(self, client, db):
        yanit = client.get('/olmayan/bir/adres/')
        assert yanit.status_code == 404
        assert 'Bu sahne boş' in yanit.content.decode()

    def test_404_giris_yapmis_kullaniciyla_da_calisir(self, yonetmen_c):
        assert yonetmen_c.get('/olmayan/').status_code == 404

    def test_500_sablonu_veritabani_gerektirmez(self, rf):
        yanit = sayfalar.hata_500(rf.get('/'))
        assert yanit.status_code == 500
        assert 'Sahnede bir aksilik oldu' in yanit.content.decode()

    def test_500_sablonu_bagimsizdir(self):
        html = loader.get_template('sahne/500.html').render()
        assert '{%' not in html and '{{' not in html


class TestGuvenlikBasliklari:
    def test_temel_basliklar(self, client, db):
        yanit = client.get(reverse('sahne:anasayfa'))
        assert yanit['X-Content-Type-Options'] == 'nosniff'
        assert yanit['X-Frame-Options'] == 'DENY'
        assert yanit['Referrer-Policy'] == 'same-origin'

    def test_csrf_zorunlu(self, db):
        from django.test import Client
        kullanici = User.objects.create_user('csrf', 'c@ornek.test', 'x-Cok-guclu-1')
        c = Client(enforce_csrf_checks=True)
        c.force_login(kullanici)
        assert c.post(reverse('sahne:cikis')).status_code == 403


class TestBaglamIslemcileri:
    def _istek(self, kullanici, topluluk_, uyelik):
        istek = RequestFactory().get('/')
        istek.user, istek.topluluk, istek.uyelik, istek.uyelikler = kullanici, topluluk_, uyelik, [uyelik]
        return istek

    def test_yaklasan_yalnizca_3_gun_ve_kadro(self, topluluk, oyuncu, oyuncu2, yonetmen, prova):
        uzak = Prova.objects.create(topluluk=topluluk, baslik='Uzak', tarih=timezone.localdate() + timedelta(days=9), saat=time(10, 0))
        uzak.katilimcilar.add(oyuncu)
        uyelik = oyuncu.uyelikler.get()
        veri = context_processors.bildirimler(self._istek(oyuncu, topluluk, uyelik))
        assert [p.pk for p in veri['yaklasan_provalar']] == [prova.pk]
        assert veri['yaklasan_veri'][0]['id'] == prova.pk
        # kadroda olmayan oyuncu bildirim almaz; yönetmen tüm yaklaşanları görür
        assert context_processors.bildirimler(self._istek(oyuncu2, topluluk, oyuncu2.uyelikler.get()))['yaklasan_prova_sayisi'] == 0
        assert context_processors.bildirimler(self._istek(yonetmen, topluluk, yonetmen.uyelikler.get()))['yaklasan_prova_sayisi'] == 1

    def test_baslamis_prova_yaklasan_sayilmaz(self, topluluk, oyuncu, yonetmen):
        simdi = timezone.localtime()
        p = Prova.objects.create(
            topluluk=topluluk, baslik='Başladı', tarih=simdi.date(),
            saat=(simdi - timedelta(minutes=30)).time().replace(second=0, microsecond=0),
        )
        p.katilimcilar.add(oyuncu)
        if (simdi - timedelta(minutes=30)).date() != simdi.date():
            pytest.skip('Gece yarısı sınırı')
        veri = context_processors.bildirimler(self._istek(oyuncu, topluluk, oyuncu.uyelikler.get()))
        assert veri['yaklasan_prova_sayisi'] == 0

    def test_anonim_ve_topluluksuz_icin_bos(self, db, yabanci):
        istek = RequestFactory().get('/')
        istek.user, istek.topluluk = yabanci, None
        assert context_processors.bildirimler(istek) == {}

    def test_topluluk_islemcisi_middleware_olmadan_da_calisir(self, db):
        veri = context_processors.topluluk(RequestFactory().get('/'))
        assert veri['aktif_topluluk'] is None and veri['yonetmen'] is False

    def test_bildirim_json_guvenli_gomulur(self, yonetmen_c, prova):
        prova.baslik = '</script><script>alert(1)</script>'
        prova.save()
        govde = yonetmen_c.get(reverse('sahne:dashboard')).content.decode()
        assert '</script><script>alert(1)' not in govde
        assert 'yaklasan-prova-veri' in govde


# ---------------------------------------------------------------------------
# Duman testi: her ekran yönetmen ve oyuncu için hatasız açılmalı
# ---------------------------------------------------------------------------
@pytest.fixture
def dolu(prova, karakter, duyuru, gorev, gecmis_prova):
    return {'prova': prova, 'karakter': karakter, 'duyuru': duyuru, 'gorev': gorev}


def _adresler(dolu, senaryo):
    p, k = dolu['prova'].pk, dolu['karakter'].pk
    s = senaryo.pk
    sv = senaryo.surumler.first().pk
    return [
        ('sahne:dashboard', []), ('sahne:prova_takvim', []), ('sahne:prova_listesi', []),
        ('sahne:prova_detay', [p]), ('sahne:senaryo_listesi', []), ('sahne:senaryo_detay', [s]),
        ('sahne:senaryo_surumler', [s]), ('sahne:senaryo_repliklerim', [s]),
        ('sahne:karakter_agaci', []), ('sahne:karakter_detay', [k]),
        ('sahne:duyuru_listesi', []), ('sahne:gorev_panosu', []), ('sahne:topluluk_ayarlar', []),
        ('sahne:topluluk_baslangic', []), ('sahne:profil', []), ('sahne:hesap_sil', []),
        ('sahne:parola_degistir', []), ('sahne:not_duzenle', None), ('sahne:senaryo_diff', [s, sv, sv]),
    ]


YONETMEN_EK = [
    ('sahne:prova_olustur', []), ('sahne:senaryo_olustur', []), ('sahne:karakter_olustur', []),
    ('sahne:duyuru_olustur', []), ('sahne:gorev_olustur', []),
]


class TestDumanTesti:
    def test_yonetmen_tum_ekranlari_acar(self, yonetmen_c, senaryo, dolu):
        hatalar = []
        adresler = [a for a in _adresler(dolu, senaryo) if a[1] is not None] + YONETMEN_EK + [
            ('sahne:prova_duzenle', [dolu['prova'].pk]), ('sahne:prova_sil', [dolu['prova'].pk]),
            ('sahne:senaryo_duzenle', [senaryo.pk]), ('sahne:senaryo_sil', [senaryo.pk]),
            ('sahne:senaryo_surum_geri_yukle', [senaryo.pk, senaryo.surumler.first().pk]),
            ('sahne:karakter_duzenle', [dolu['karakter'].pk]), ('sahne:karakter_sil', [dolu['karakter'].pk]),
            ('sahne:duyuru_duzenle', [dolu['duyuru'].pk]), ('sahne:duyuru_sil', [dolu['duyuru'].pk]),
            ('sahne:gorev_duzenle', [dolu['gorev'].pk]), ('sahne:gorev_sil', [dolu['gorev'].pk]),
        ]
        for ad, args in adresler:
            yanit = yonetmen_c.get(reverse(ad, args=args))
            if yanit.status_code != 200:
                hatalar.append((ad, yanit.status_code))
        assert hatalar == []

    def test_oyuncu_izinli_ekranlari_acar(self, oyuncu_c, senaryo, dolu):
        hatalar = []
        for ad, args in _adresler(dolu, senaryo):
            if args is None:
                continue
            yanit = oyuncu_c.get(reverse(ad, args=args))
            if yanit.status_code != 200:
                hatalar.append((ad, yanit.status_code))
        assert hatalar == []

    def test_teknik_ekip_panosu_ve_dashboard(self, teknik, gorev, prova):
        c = istemci(teknik)
        assert c.get(reverse('sahne:dashboard')).status_code == 200
        assert 'Görevlerim' in c.get(reverse('sahne:dashboard')).content.decode()
        assert c.get(reverse('sahne:gorev_panosu')).status_code == 200

    def test_navbar_rol_ve_topluluk_bilgisi(self, yonetmen_c, oyuncu_c):
        assert 'Prova Planla' in yonetmen_c.get(reverse('sahne:dashboard')).content.decode()
        govde = oyuncu_c.get(reverse('sahne:dashboard')).content.decode()
        assert 'Prova Planla' not in govde and 'Kandil Sahne' in govde

    def test_cikis_formu_post_ve_csrf_iceriyor(self, yonetmen_c):
        govde = yonetmen_c.get(reverse('sahne:dashboard')).content.decode()
        assert 'action="/cikis/"' in govde and 'method="post"' in govde
        assert 'href="/cikis/"' not in govde          # eski GET çıkış bağlantısı kalmadı

    def test_statik_dosyalar_sablonda_var(self, yonetmen_c):
        govde = yonetmen_c.get(reverse('sahne:dashboard')).content.decode()
        assert 'sahne/css/style.css' in govde and 'sahne/img/favicon.svg' in govde

    def test_onay_sayfasi_geri_baglantisi(self, yonetmen_c, prova):
        govde = yonetmen_c.get(reverse('sahne:prova_sil', args=[prova.pk])).content.decode()
        assert reverse('sahne:prova_detay', args=[prova.pk]) in govde
        assert 'javascript:' not in govde

    def test_hicbir_sayfada_javascript_baglantisi_yok(self, yonetmen_c, senaryo, dolu):
        for ad, args in _adresler(dolu, senaryo):
            if args is None:
                continue
            assert 'href="javascript:' not in yonetmen_c.get(reverse(ad, args=args)).content.decode(), ad
