"""
Saldırgan gözüyle yazılmış güvenlik testleri (güvenlik denetimi, 2026-10-03).

Her sınıf, gerçek bir saldırı senaryosunu dener; amaç "kod doğru çalışıyor mu" değil
"biri kötü niyetle zorlarsa ne olur" sorusunu yanıtlamaktır. Bazıları denetimde bulunan
ve düzeltilen açıkların gerileme (regression) testleridir (docs/SECURITY_AUDIT.md).
"""
import re
import time
from urllib.parse import quote

import pytest
from django.contrib.auth.models import User
from django.contrib.auth.tokens import default_token_generator
from django.contrib.sessions.models import Session
from django.core import mail
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import Client
from django.urls import reverse
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode

from sahne.diff import satir_farki
from sahne.models import (
    Duyuru,
    Gorev,
    Karakter,
    KarakterNotu,
    Mesaj,
    Profil,
    Prova,
    Senaryo,
    SenaryoSurum,
    Topluluk,
    Uyelik,
    Yoklama,
)
from tests.conftest import PAROLA, istemci, pdf_dosyasi, uye_yap


def giris_dene(client, kadi, parola, xff=None):
    ekstra = {'HTTP_X_FORWARDED_FOR': xff} if xff else {}
    return client.post(
        reverse('sahne:giris'), {'username': kadi, 'password': parola}, **ekstra
    )


def kilit_mesaji_var(yanit):
    return 'Çok fazla' in yanit.content.decode()


# ---------------------------------------------------------------------------
# 1) Kaba kuvvet: X-Forwarded-For sahteciliği ve dağıtık deneme
# ---------------------------------------------------------------------------
class TestKabaKuvvet:
    def test_sahte_xff_ile_giris_kilidi_asilamaz(self, client, yabanci, settings):
        """İstemci başlığın SOL tarafını istediği gibi yazabilir; vekilin eklediği SAĞ değer sabittir."""
        settings.SA_PROXY_ARKASINDA = True
        for i in range(settings.SA_GIRIS_MAKS_DENEME):
            giris_dene(client, 'yabanci', f'yanlis-{i}', xff=f'10.0.0.{i}, 203.0.113.9')
        yanit = giris_dene(client, 'yabanci', PAROLA, xff='10.9.9.9, 203.0.113.9')
        assert kilit_mesaji_var(yanit)
        assert '_auth_user_id' not in client.session

    def test_vekil_yokken_xff_basligi_yok_sayilir(self, client, yabanci, settings):
        settings.SA_PROXY_ARKASINDA = False
        for i in range(settings.SA_GIRIS_MAKS_DENEME):
            giris_dene(client, 'yabanci', f'yanlis-{i}', xff=f'10.0.0.{i}')
        yanit = giris_dene(client, 'yabanci', PAROLA, xff='10.9.9.9')
        assert kilit_mesaji_var(yanit) and '_auth_user_id' not in client.session

    def test_dagitik_deneme_hedef_hesabi_kullanici_basina_kilitler(self, client, yabanci, settings):
        """Her istekte tamamen farklı IP (botnet): IP'den bağımsız kullanıcı sınırı devreye girer."""
        settings.SA_PROXY_ARKASINDA = True
        for i in range(settings.SA_GIRIS_KULLANICI_MAKS):
            giris_dene(client, 'yabanci', f'yanlis-{i}', xff=f'198.51.100.{i}')
        yanit = giris_dene(client, 'yabanci', PAROLA, xff='198.51.100.250')
        assert kilit_mesaji_var(yanit)
        assert '_auth_user_id' not in client.session

    def test_kilit_buyuk_kucuk_harfle_atlatilamaz(self, client, yabanci, settings):
        for i in range(settings.SA_GIRIS_MAKS_DENEME):
            giris_dene(client, 'YABANCI', f'yanlis-{i}')
        assert kilit_mesaji_var(giris_dene(client, 'yabanci', PAROLA))

    def test_sifirlama_istegi_sahte_xff_ile_asilamaz(self, client, yabanci, settings):
        from sahne.views.hesap import ParolaSifirlaGorunumu

        settings.SA_PROXY_ARKASINDA = True
        for i in range(ParolaSifirlaGorunumu.MAKS_ISTEK_SAATTE + 5):
            client.post(
                reverse('sahne:parola_sifirla'), {'email': yabanci.email},
                HTTP_X_FORWARDED_FOR=f'10.1.1.{i}, 203.0.113.9',
            )
        assert len(mail.outbox) <= ParolaSifirlaGorunumu.MAKS_ISTEK_SAATTE

    def test_yonetim_paneli_girisi_kaba_kuvvete_karsi_korunur(self, client, db, settings):
        yonetici = User.objects.create_superuser('kok', 'kok@ornek.test', PAROLA)
        adres = reverse('admin:login')
        for i in range(settings.SA_GIRIS_MAKS_DENEME):
            client.post(adres, {'username': 'kok', 'password': f'yanlis-{i}', 'next': '/yonetim/'})
        client.post(adres, {'username': 'kok', 'password': PAROLA, 'next': '/yonetim/'})
        assert '_auth_user_id' not in client.session, 'doğru parola bile kilitliyken kabul edildi'
        assert yonetici.is_superuser

    def test_kayit_hizi_ip_basina_sinirlidir(self, client, db, settings):
        settings.SA_PROXY_ARKASINDA = True
        limit = settings.SA_KAYIT_MAKS_SAATTE
        olusanlar = 0
        for i in range(limit + 5):
            c = Client()   # her kayıt yeni bir tarayıcı gibi
            c.post(reverse('sahne:kayit'), {
                'username': f'spam{i}', 'ad_soyad': 'Spam Hesap', 'email': f'spam{i}@ornek.test',
                'password1': PAROLA, 'password2': PAROLA,
            }, HTTP_X_FORWARDED_FOR=f'10.2.2.{i}, 203.0.113.77')
            olusanlar = User.objects.filter(username__startswith='spam').count()
        assert olusanlar == limit

    def test_ziyaretci_girisi_hiz_sinirlidir(self, db, settings):
        settings.SA_ZIYARETCI_MODU = True
        u = User.objects.create(username='ziyaretci')
        u.set_unusable_password()
        u.save()
        topluluk = Topluluk.objects.create(ad='Demo')
        uye_yap(u, topluluk, Uyelik.YONETMEN)
        girenler = 0
        for _ in range(settings.SA_ZIYARETCI_MAKS_SAATTE + 10):
            c = Client()
            c.post(reverse('sahne:ziyaretci_girisi'))
            girenler += '_auth_user_id' in c.session
        assert girenler == settings.SA_ZIYARETCI_MAKS_SAATTE


# ---------------------------------------------------------------------------
# 2) Hizmet reddi (DoS): pahalı işlemlere kötü niyetli girdi
# ---------------------------------------------------------------------------
class TestHizmetReddi:
    def test_tek_satirlik_dev_metinde_diff_hizlidir(self):
        a = ' '.join(f'kelime{i}' for i in range(12000))
        b = ' '.join(f'baska{i}' for i in range(12000))
        t = time.perf_counter()
        sonuc = satir_farki(a, b)
        assert time.perf_counter() - t < 3
        assert sonuc.degisti_mi

    def test_tekrarli_satirlarda_diff_hizlidir(self):
        a = '\n'.join(['x'] * 12000)
        b = '\n'.join(['x'] * 6000 + [f'y{i}' for i in range(5)] + ['x'] * 6000)
        t = time.perf_counter()
        satir_farki(a, b)
        assert time.perf_counter() - t < 3

    def test_cok_satirli_metinde_diff_hizlidir(self):
        a = '\n'.join(f'satir {i % 7}' for i in range(60000))
        b = '\n'.join(f'satir {i % 5}' for i in range(60000))
        t = time.perf_counter()
        satir_farki(a, b)
        assert time.perf_counter() - t < 3

    def test_diff_gercekci_degisikligi_hala_dogru_gosterir(self):
        eski = 'NURAY\nMerhaba dünya.\n\nFERİT\nSelam.'
        yeni = 'NURAY\nMerhaba evren.\n\nFERİT\nSelam.'
        sonuc = satir_farki(eski, yeni)
        assert (sonuc.eklenen, sonuc.silinen) == (1, 1)
        assert any('<mark>' in s.html for s in sonuc.satirlar)

    def test_senaryo_metni_boyut_siniri(self, yonetmen_c, settings):
        settings.SA_MAKS_METIN_KARAKTER = 1000
        yanit = yonetmen_c.post(reverse('sahne:senaryo_olustur'), {
            'baslik': 'Dev', 'versiyon': '1.0', 'ozet': '', 'icerik': 'a' * 1001,
        })
        assert yanit.status_code == 200 and not Senaryo.objects.filter(baslik='Dev').exists()

    def test_diger_metin_alanlari_sinirlidir(self, yonetmen_c, topluluk):
        dev = 'x' * 200_000
        yonetmen_c.post(reverse('sahne:duyuru_olustur'), {'baslik': 'Dev', 'icerik': dev})
        yonetmen_c.post(reverse('sahne:gorev_olustur'), {
            'baslik': 'Dev', 'kategori': 'diger', 'durum': 'yapilacak', 'aciklama': dev,
        })
        assert not Duyuru.objects.filter(baslik='Dev').exists()
        assert not Gorev.objects.filter(baslik='Dev').exists()


# ---------------------------------------------------------------------------
# 3) Güvenlik başlıkları ve önbellek
# ---------------------------------------------------------------------------
class TestBasliklar:
    def test_csp_katidir(self, client, db):
        csp = client.get(reverse('sahne:giris'))['Content-Security-Policy']
        assert "default-src 'self'" in csp
        assert "script-src 'self'" in csp and "script-src 'self' 'unsafe-inline'" not in csp
        assert "object-src 'none'" in csp and "frame-ancestors 'none'" in csp
        assert "base-uri 'self'" in csp and "form-action 'self'" in csp
        assert 'unsafe-eval' not in csp

    def test_csp_hata_sayfalarinda_ve_yonlendirmelerde_de_var(self, client, db, yabanci):
        assert 'Content-Security-Policy' in client.get('/yok-boyle-bir-sayfa/')
        assert 'Content-Security-Policy' in client.get(reverse('sahne:dashboard'))   # → girişe yönlendirme

    def test_diger_basliklar(self, client, db):
        yanit = client.get(reverse('sahne:giris'))
        assert yanit['X-Content-Type-Options'] == 'nosniff'
        assert yanit['X-Frame-Options'] == 'DENY'
        assert yanit['Referrer-Policy'] == 'same-origin'
        assert yanit['Cross-Origin-Opener-Policy'] == 'same-origin'
        assert 'camera=()' in yanit['Permissions-Policy']

    def test_oturumlu_sayfalar_onbelleklenmez(self, yonetmen_c):
        """Çıkıştan sonra 'geri' tuşu özel sayfayı göstermesin (paylaşılan bilgisayar)."""
        assert 'no-store' in yonetmen_c.get(reverse('sahne:dashboard'))['Cache-Control']

    def test_cerez_bayraklari(self, client, yabanci):
        yanit = client.post(reverse('sahne:giris'), {'username': 'yabanci', 'password': PAROLA})
        cerez = yanit.cookies['sessionid']
        assert cerez['httponly'] and cerez['samesite'] == 'Lax'


class TestCspUyumu:
    """CSP 'script-src self' ise sayfalarda satır içi betik/olay işleyicisi olmamalı (aksi halde bozulur)."""

    def test_sayfalar_satir_ici_betik_ve_dis_kaynak_icermez(self, yonetmen_c, prova, senaryo, karakter,
                                                            duyuru, gorev):
        sayfalar = [
            ('sahne:dashboard', []), ('sahne:prova_takvim', []), ('sahne:prova_listesi', []),
            ('sahne:prova_detay', [prova.pk]), ('sahne:prova_olustur', []),
            ('sahne:senaryo_listesi', []), ('sahne:senaryo_detay', [senaryo.pk]),
            ('sahne:senaryo_olustur', []), ('sahne:senaryo_surumler', [senaryo.pk]),
            ('sahne:senaryo_repliklerim', [senaryo.pk]), ('sahne:karakter_agaci', []),
            ('sahne:karakter_detay', [karakter.pk]), ('sahne:duyuru_listesi', []),
            ('sahne:gorev_panosu', []), ('sahne:topluluk_ayarlar', []), ('sahne:profil', []),
            ('sahne:topluluk_baslangic', []), ('sahne:hakkinda', []), ('sahne:gizlilik', []),
        ]
        for ad, args in sayfalar:
            html = yonetmen_c.get(reverse(ad, args=args)).content.decode()
            assert not re.search(r'<script(?![^>]*\bsrc=)(?![^>]*type="application/json")[^>]*>', html), ad
            assert not re.search(r'\son[a-z]+\s*=\s*["\']', html), f'{ad}: satır içi olay işleyicisi'
            assert 'javascript:' not in html.lower(), ad
            assert not re.search(r'<(?:script|link|img|iframe)[^>]+(?:src|href)="https?://', html), \
                f'{ad}: dış kaynak yükleniyor'


# ---------------------------------------------------------------------------
# 4) XSS: her kullanıcı girdisi alanına saldırı dizgisi
# ---------------------------------------------------------------------------
XSS = '"><i x=1>'
HAM = '<i x=1>'
KACIS = '&lt;i x=1&gt;'


@pytest.fixture
def zehirli(db, topluluk, yonetmen, oyuncu, teknik, prova, senaryo, karakter, duyuru, gorev):
    """Her metin alanı saldırı dizgisi taşıyan eksiksiz bir topluluk."""
    topluluk.ad, topluluk.aciklama = f'T{XSS}', XSS
    topluluk.save()
    for u in (yonetmen, oyuncu, teknik):
        u.first_name = u.last_name = XSS
        u.save()
        u.profil.sahne_adi = u.profil.biyografi = XSS
        u.profil.save()
    senaryo.baslik, senaryo.ozet, senaryo.dosya_adi = XSS, XSS, XSS
    senaryo.icerik = f'{XSS}\n\nNURAY\n{XSS}\n\nFERİT\n{XSS}'
    senaryo.save()
    eski = senaryo.surumler.get()
    eski.degisiklik_notu, eski.dosya_adi, eski.versiyon = XSS, XSS, '1.0'
    eski.save()
    yeni = SenaryoSurum.objects.create(
        senaryo=senaryo, versiyon='1.1', icerik=f'{XSS} değişti\n\nNURAY\nbaşka {XSS}',
        degisiklik_notu=XSS, olusturan=yonetmen,
    )
    karakter.ad, karakter.grup, karakter.aciklama = 'Nuray', XSS, XSS
    karakter.save()
    nt = KarakterNotu.objects.create(
        karakter=karakter, yazar=yonetmen, baslik=XSS, icerik=XSS, paylasimli=True
    )
    prova.baslik, prova.yer, prova.aciklama = XSS, XSS, XSS
    prova.save()
    Yoklama.objects.create(prova=prova, kullanici=prova.katilimcilar.first(), durum='evet', not_metni=XSS)
    duyuru.baslik = duyuru.icerik = XSS
    duyuru.save()
    gorev.baslik, gorev.aciklama = XSS, XSS
    gorev.save()
    return {
        'senaryo': senaryo, 'eski': eski, 'yeni': yeni, 'karakter': karakter, 'not': nt,
        'prova': prova, 'duyuru': duyuru, 'gorev': gorev,
    }


class TestXss:
    def _sayfalar(self, z):
        s, k = z['senaryo'], z['karakter']
        return [
            ('sahne:dashboard', []), ('sahne:prova_takvim', []), ('sahne:prova_listesi', []),
            ('sahne:prova_detay', [z['prova'].pk]), ('sahne:prova_duzenle', [z['prova'].pk]),
            ('sahne:prova_sil', [z['prova'].pk]), ('sahne:prova_olustur', []),
            ('sahne:senaryo_listesi', []), ('sahne:senaryo_detay', [s.pk]),
            ('sahne:senaryo_duzenle', [s.pk]), ('sahne:senaryo_sil', [s.pk]),
            ('sahne:senaryo_surumler', [s.pk]),
            ('sahne:senaryo_diff', [s.pk, z['eski'].pk, z['yeni'].pk]),
            ('sahne:senaryo_surum_geri_yukle', [s.pk, z['eski'].pk]),
            ('sahne:senaryo_repliklerim', [s.pk]), ('sahne:karakter_agaci', []),
            ('sahne:karakter_detay', [k.pk]), ('sahne:karakter_duzenle', [k.pk]),
            ('sahne:karakter_sil', [k.pk]), ('sahne:not_duzenle', [z['not'].pk]),
            ('sahne:duyuru_listesi', []), ('sahne:duyuru_duzenle', [z['duyuru'].pk]),
            ('sahne:gorev_panosu', []), ('sahne:gorev_duzenle', [z['gorev'].pk]),
            ('sahne:topluluk_ayarlar', []), ('sahne:profil', []), ('sahne:topluluk_baslangic', []),
        ]

    def test_yonetmen_icin_tum_sayfalar_kacislidir(self, yonetmen_c, zehirli):
        kacisli_goruldu = False
        for ad, args in self._sayfalar(zehirli):
            yanit = yonetmen_c.get(reverse(ad, args=args))
            assert yanit.status_code == 200, ad
            html = yanit.content.decode()
            assert HAM not in html, f'{ad}: kaçışsız HTML enjeksiyonu'
            kacisli_goruldu |= KACIS in html
        assert kacisli_goruldu, 'test verisi hiçbir sayfada görünmedi (test geçersiz)'

    def test_oyuncu_icin_tum_sayfalar_kacislidir(self, oyuncu_c, zehirli):
        for ad, args in self._sayfalar(zehirli):
            yanit = oyuncu_c.get(reverse(ad, args=args))
            if yanit.status_code == 200:
                assert HAM not in yanit.content.decode(), ad

    def test_arama_ve_sorgu_parametreleri_kacislidir(self, yonetmen_c, zehirli):
        for ad in ('sahne:senaryo_listesi', 'sahne:prova_listesi'):
            html = yonetmen_c.get(reverse(ad), {'q': XSS}).content.decode()
            assert HAM not in html, ad
        html = yonetmen_c.get(reverse('sahne:senaryo_repliklerim', args=[zehirli['senaryo'].pk]),
                              {'karakter': XSS}).content.decode()
        assert HAM not in html

    def test_flash_mesajlari_kacislidir(self, yonetmen_c, topluluk):
        yanit = yonetmen_c.post(reverse('sahne:topluluk_baslangic'), {
            'islem': 'kur', 'kur-ad': f'Yeni{XSS}', 'kur-aciklama': '',
        }, follow=True)
        assert HAM not in yanit.content.decode()

    def test_ical_aciklamalari_satir_enjeksiyonuna_karsi_kacislidir(self, yonetmen, prova):
        prova.baslik = 'A\r\nBEGIN:VALARM\r\nACTION:EMAIL'
        prova.aciklama = 'x\nATTENDEE:mailto:kotu@example.com'
        prova.save()
        c = istemci(yonetmen)
        c.get(reverse('sahne:profil'))
        anahtar = Profil.objects.get(kullanici=yonetmen).takvim_anahtari
        metin = c.get(reverse('sahne:takvim_ical', args=[anahtar])).content.decode()
        satirlar = metin.split('\r\n')
        assert 'BEGIN:VALARM' not in satirlar and not any(s.startswith('ATTENDEE') for s in satirlar)


# ---------------------------------------------------------------------------
# 5) CSRF
# ---------------------------------------------------------------------------
class TestCsrf:
    def test_tum_degistirici_uclar_csrf_ister(self, yonetmen, prova, senaryo, karakter, duyuru, gorev):
        c = Client(enforce_csrf_checks=True)
        c.force_login(yonetmen)
        uyelik = Uyelik.objects.get(kullanici=yonetmen)
        mesaj = Mesaj.objects.create(topluluk=uyelik.topluluk, yazar=yonetmen, metin='x')
        uclar = [
            ('sahne:sohbet', []), ('sahne:mesaj_sil', [mesaj.pk]),
            ('sahne:prova_olustur', []), ('sahne:prova_duzenle', [prova.pk]),
            ('sahne:prova_sil', [prova.pk]), ('sahne:yoklama_ver', [prova.pk]),
            ('sahne:senaryo_olustur', []), ('sahne:senaryo_duzenle', [senaryo.pk]),
            ('sahne:senaryo_sil', [senaryo.pk]),
            ('sahne:senaryo_surum_geri_yukle', [senaryo.pk, senaryo.surumler.first().pk]),
            ('sahne:karakter_olustur', []), ('sahne:karakter_duzenle', [karakter.pk]),
            ('sahne:karakter_sil', [karakter.pk]), ('sahne:not_ekle', [karakter.pk]),
            ('sahne:duyuru_olustur', []), ('sahne:duyuru_duzenle', [duyuru.pk]),
            ('sahne:duyuru_sil', [duyuru.pk]), ('sahne:gorev_olustur', []),
            ('sahne:gorev_duzenle', [gorev.pk]), ('sahne:gorev_sil', [gorev.pk]),
            ('sahne:gorev_durum', [gorev.pk]), ('sahne:topluluk_baslangic', []),
            ('sahne:topluluk_degistir', []), ('sahne:topluluk_ayarlar', []),
            ('sahne:davet_yenile', []), ('sahne:topluluk_ayril', []),
            ('sahne:uye_rol', [uyelik.pk]), ('sahne:uye_cikar', [uyelik.pk]),
            ('sahne:profil', []), ('sahne:takvim_anahtari_yenile', []), ('sahne:hesap_sil', []),
            ('sahne:cikis', []), ('sahne:parola_degistir', []),
        ]
        for ad, args in uclar:
            assert c.post(reverse(ad, args=args), {}).status_code == 403, ad
        assert Prova.objects.filter(pk=prova.pk).exists() and Senaryo.objects.filter(pk=senaryo.pk).exists()
        assert list(Mesaj.objects.all()) == [mesaj]
        assert '_auth_user_id' in c.session

    @pytest.mark.parametrize('ad', ['sahne:giris', 'sahne:kayit', 'sahne:parola_sifirla'])
    def test_anonim_formlar_da_csrf_ister(self, db, ad):
        c = Client(enforce_csrf_checks=True)
        assert c.post(reverse(ad), {'username': 'x', 'password': 'y', 'email': 'a@b.c'}).status_code == 403

    def test_get_ile_durum_degistirilemez(self, yonetmen_c, prova, topluluk):
        for ad, args in [('sahne:prova_sil', [prova.pk]), ('sahne:davet_yenile', []),
                         ('sahne:topluluk_ayril', []), ('sahne:takvim_anahtari_yenile', []),
                         ('sahne:cikis', []), ('sahne:topluluk_degistir', [])]:
            assert yonetmen_c.get(reverse(ad, args=args)).status_code in (200, 302, 405), ad
        assert Prova.objects.filter(pk=prova.pk).exists()
        assert Topluluk.objects.filter(pk=topluluk.pk).exists()
        assert Uyelik.objects.filter(topluluk=topluluk).exists()


# ---------------------------------------------------------------------------
# 6) Açık yönlendirme
# ---------------------------------------------------------------------------
KOTU_NEXT = [
    'https://evil.example/', '//evil.example/', '/\\evil.example', '\\\\evil.example',
    'javascript:alert(1)', 'http:evil.example', '///evil.example', 'https:evil.example',
    'data:text/html,<script>alert(1)</script>',
]


class TestAcikYonlendirme:
    @pytest.mark.parametrize('adres', KOTU_NEXT)
    def test_giris_next(self, yabanci, adres):
        c = Client()
        yanit = c.post(
            f"{reverse('sahne:giris')}?next={quote(adres, safe='')}",
            {'username': 'yabanci', 'password': PAROLA},
        )
        konum = yanit['Location']
        assert konum.startswith('/') and not konum.startswith('//') and 'evil' not in konum, konum

    @pytest.mark.parametrize('adres', KOTU_NEXT)
    def test_kayit_next(self, db, adres):
        c = Client()
        yanit = c.post(reverse('sahne:kayit'), {
            'username': 'yeni', 'ad_soyad': 'Yeni Kişi', 'email': 'yeni@ornek.test',
            'password1': PAROLA, 'password2': PAROLA, 'next': adres,
        })
        konum = yanit['Location']
        assert konum.startswith('/') and not konum.startswith('//') and 'evil' not in konum, konum

    @pytest.mark.parametrize('adres', KOTU_NEXT)
    def test_topluluk_degistir_next(self, yonetmen_c, topluluk, adres):
        yanit = yonetmen_c.post(reverse('sahne:topluluk_degistir'), {'topluluk': topluluk.pk, 'next': adres})
        konum = yanit['Location']
        assert konum.startswith('/') and not konum.startswith('//') and 'evil' not in konum, konum


# ---------------------------------------------------------------------------
# 7) Dosya yükleme saldırıları
# ---------------------------------------------------------------------------
def _senaryo_yukle(c, dosya, baslik='Yük'):
    return c.post(reverse('sahne:senaryo_olustur'), {
        'baslik': baslik, 'versiyon': '1.0', 'ozet': '', 'icerik': '', 'dosya': dosya,
    })


class TestYukleme:
    @pytest.mark.parametrize('ad, icerik', [
        ('x.html', b'<script>alert(1)</script>'), ('x.svg', b'<svg onload=alert(1)>'),
        ('x.php', b'<?php system($_GET[0]); ?>'), ('x.exe', b'MZ\x90\x00'), ('x.js', b'alert(1)'),
        ('x.pdf.exe', b'%PDF-1.4'), ('x', b'%PDF-1.4'), ('x.', b'%PDF-1.4'),
        ('x.HTM', b'<html>'), ('x.pdf.html', b'%PDF-1.4'), ('x.jsp', b'<%'),
    ])
    def test_tehlikeli_uzantilar_reddedilir(self, yonetmen_c, settings, tmp_path, ad, icerik):
        settings.MEDIA_ROOT = tmp_path
        yanit = _senaryo_yukle(yonetmen_c, SimpleUploadedFile(ad, icerik))
        assert yanit.status_code == 200 and not Senaryo.objects.filter(baslik='Yük').exists()
        assert not list(tmp_path.rglob('*.*'))

    def test_pdf_uzantili_html_icerik_reddedilir(self, yonetmen_c, settings, tmp_path):
        settings.MEDIA_ROOT = tmp_path
        yanit = _senaryo_yukle(yonetmen_c, SimpleUploadedFile('sahte.pdf', b'<html><script>alert(1)</script>'))
        assert yanit.status_code == 200 and not Senaryo.objects.exists()

    def test_gecit_yolu_adi_diske_yazilmaz(self, yonetmen_c, settings, tmp_path):
        settings.MEDIA_ROOT = tmp_path / 'medya'
        _senaryo_yukle(yonetmen_c, pdf_dosyasi('../../kacis.pdf'))
        s = Senaryo.objects.get(baslik='Yük')
        assert re.fullmatch(r'senaryolar/[0-9a-f]{32}\.pdf', s.dosya.name), s.dosya.name
        assert not (tmp_path / 'kacis.pdf').exists() and not (tmp_path.parent / 'kacis.pdf').exists()

    def test_boyut_siniri(self, yonetmen_c, settings, tmp_path):
        settings.MEDIA_ROOT = tmp_path
        settings.SA_MAKS_DOSYA_MB = 1
        yanit = _senaryo_yukle(yonetmen_c, pdf_dosyasi('buyuk.pdf', boyut=2 * 1024 * 1024))
        assert yanit.status_code == 200 and not Senaryo.objects.exists()

    def test_indirme_basliklari_guvenlidir(self, yonetmen_c, settings, tmp_path):
        settings.MEDIA_ROOT = tmp_path
        _senaryo_yukle(yonetmen_c, pdf_dosyasi('oyun.pdf'))
        s = Senaryo.objects.get(baslik='Yük')
        yanit = yonetmen_c.get(reverse('sahne:senaryo_dosya', args=[s.pk]))
        assert yanit.status_code == 200
        assert yanit['Content-Disposition'].startswith('attachment')
        assert yanit['X-Content-Type-Options'] == 'nosniff'
        assert 'html' not in yanit['Content-Type']

    def test_dosya_adinda_satir_sonu_basliga_enjekte_edilemez(self, yonetmen_c, yonetmen, settings, tmp_path):
        """RFC 2231 kodlu ad ile CR/LF sokulmaya çalışılır; sunucu 500 vermemeli, başlık enjekte edilmemeli."""
        settings.MEDIA_ROOT = tmp_path
        sinir = 'XSINIRX'
        govde = (
            f'--{sinir}\r\nContent-Disposition: form-data; name="baslik"\r\n\r\nYük\r\n'
            f'--{sinir}\r\nContent-Disposition: form-data; name="versiyon"\r\n\r\n1.0\r\n'
            f'--{sinir}\r\nContent-Disposition: form-data; name="dosya"; '
            f"filename*=UTF-8''a%0D%0AX-Enjekte%3A%201.pdf\r\nContent-Type: application/pdf\r\n\r\n"
        ).encode() + b'%PDF-1.4\n' + f'\r\n--{sinir}--\r\n'.encode()
        yonetmen_c.post(
            reverse('sahne:senaryo_olustur'), data=govde,
            content_type=f'multipart/form-data; boundary={sinir}',
        )
        s = Senaryo.objects.filter(baslik='Yük').first()
        assert s is not None
        assert not any(ord(k) < 32 for k in s.dosya_adi)
        yanit = yonetmen_c.get(reverse('sahne:senaryo_dosya', args=[s.pk]))
        assert yanit.status_code == 200 and 'X-Enjekte' not in yanit

    def test_dosya_baska_topluluga_ve_anonime_kapali(self, yonetmen_c, settings, tmp_path, diger):
        settings.MEDIA_ROOT = tmp_path
        _senaryo_yukle(yonetmen_c, pdf_dosyasi())
        s = Senaryo.objects.get(baslik='Yük')
        adres = reverse('sahne:senaryo_dosya', args=[s.pk])
        assert Client().get(adres).status_code == 302
        yabanci_c = istemci(diger['yonetmen'])
        assert yabanci_c.get(adres).status_code == 404

    def test_media_yolu_yayinlanmaz(self, yonetmen_c, settings, tmp_path):
        settings.MEDIA_ROOT = tmp_path
        _senaryo_yukle(yonetmen_c, pdf_dosyasi())
        s = Senaryo.objects.get(baslik='Yük')
        for onek in ('/media/', '/static/', '/'):
            assert yonetmen_c.get(onek + s.dosya.name).status_code == 404


# ---------------------------------------------------------------------------
# 8) Ziyaretçi (salt okunur) modunu atlatma denemeleri
# ---------------------------------------------------------------------------
@pytest.fixture
def ziyaretci_c(db, settings, topluluk, prova, senaryo, karakter, duyuru, gorev):
    settings.SA_ZIYARETCI_MODU = True
    u = User.objects.create(username='ziyaretci')
    u.set_unusable_password()
    u.save()
    uye_yap(u, topluluk, Uyelik.YONETMEN)
    c = Client()
    c.post(reverse('sahne:ziyaretci_girisi'))
    assert '_auth_user_id' in c.session
    return c


def _durum_ozeti():
    return (
        User.objects.count(), Topluluk.objects.count(), Uyelik.objects.count(), Prova.objects.count(),
        Senaryo.objects.count(), SenaryoSurum.objects.count(), Karakter.objects.count(),
        KarakterNotu.objects.count(), Duyuru.objects.count(), Gorev.objects.count(),
        Yoklama.objects.count(), tuple(Profil.objects.values_list('pk', 'takvim_anahtari', 'sahne_adi')),
        tuple(Topluluk.objects.values_list('ad', 'davet_kodu')),
    )


class TestZiyaretciAtlatma:
    @pytest.mark.parametrize('yontem', ['put', 'patch', 'delete', 'options', 'trace'])
    def test_alisilmadik_http_yontemleri_veri_degistirmez(self, ziyaretci_c, prova, yontem):
        once = _durum_ozeti()
        for adres in (reverse('sahne:prova_sil', args=[prova.pk]), reverse('sahne:duyuru_olustur'),
                      reverse('sahne:topluluk_ayarlar')):
            yanit = getattr(ziyaretci_c, yontem)(adres)
            assert yanit.status_code in (200, 302, 405), (yontem, adres, yanit.status_code)
        assert _durum_ozeti() == once

    def test_yontem_gecersiz_kilma_basliklari_ise_yaramaz(self, ziyaretci_c, prova):
        once = _durum_ozeti()
        ziyaretci_c.get(reverse('sahne:prova_sil', args=[prova.pk]),
                        HTTP_X_HTTP_METHOD_OVERRIDE='POST', HTTP_X_METHOD_OVERRIDE='POST')
        ziyaretci_c.get(reverse('sahne:prova_sil', args=[prova.pk]) + '?_method=POST')
        assert _durum_ozeti() == once

    @pytest.mark.parametrize('adres', [
        '/profil', '/profil/', '//profil/', '/profil/./', '/profil/../profil/', '/yonetim', '/yonetim/',
        '/yonetim/login/', '/yonetim/sahne/prova/', '/yonetim/auth/user/', '/parola/degistir/',
        '/profil/takvim-anahtari/', '/profil/sil/',
    ])
    def test_yasakli_sayfalar_gezinirken_de_kapali(self, ziyaretci_c, adres):
        yanit = ziyaretci_c.get(adres, follow=True)
        govde = yanit.content.decode()
        assert 'name="password"' not in govde and 'id="id_old_password"' not in govde
        assert 'Parolayı değiştir' not in govde and 'Hesabı sil' not in govde

    def test_ziyaretci_hicbir_get_ile_veri_degistirmez(self, ziyaretci_c, prova, senaryo, karakter, duyuru, gorev):
        once = _durum_ozeti()
        adresler = [
            reverse(ad, args=args) for ad, args in [
                ('sahne:dashboard', []), ('sahne:prova_takvim', []), ('sahne:prova_listesi', []),
                ('sahne:prova_detay', [prova.pk]), ('sahne:prova_duzenle', [prova.pk]),
                ('sahne:senaryo_detay', [senaryo.pk]), ('sahne:senaryo_surumler', [senaryo.pk]),
                ('sahne:senaryo_repliklerim', [senaryo.pk]), ('sahne:karakter_agaci', []),
                ('sahne:karakter_detay', [karakter.pk]), ('sahne:duyuru_listesi', []),
                ('sahne:gorev_panosu', []), ('sahne:topluluk_ayarlar', []), ('sahne:profil', []),
                ('sahne:topluluk_baslangic', []),
            ]
        ]
        for adres in adresler:
            ziyaretci_c.get(adres)
        assert _durum_ozeti() == once

    def test_ziyaretci_adi_kayitta_ayrilmistir(self, client, db):
        for kadi in ('ziyaretci', 'Ziyaretci', 'ZIYARETCI'):
            client.post(reverse('sahne:kayit'), {
                'username': kadi, 'ad_soyad': 'Sahte Ziyaretçi', 'email': f'{kadi}@ornek.test',
                'password1': PAROLA, 'password2': PAROLA,
            })
        assert not User.objects.filter(username__iexact='ziyaretci').exists()

    def test_parola_sifirlama_ziyaretciye_baglanti_gondermez(self, client, ziyaretci_c):
        u = User.objects.get(username='ziyaretci')
        u.email = 'ziyaretci@ornek.test'
        u.save()
        client.post(reverse('sahne:parola_sifirla'), {'email': u.email})
        assert mail.outbox == []


# ---------------------------------------------------------------------------
# 9) Hesap güvenliği: oturum, parola sıfırlama, yetki yükseltme
# ---------------------------------------------------------------------------
class TestHesapGuvenligi:
    def test_giriste_oturum_anahtari_degisir(self, yabanci):
        c = Client()
        s = c.session
        s['onceki'] = 1
        s.save()
        eski = s.session_key
        c.post(reverse('sahne:giris'), {'username': 'yabanci', 'password': PAROLA})
        assert c.session.session_key != eski
        assert not Session.objects.filter(session_key=eski).exists()

    def test_cikis_oturumu_sunucuda_siler(self, yabanci):
        c = istemci(yabanci)
        anahtar = c.session.session_key
        c.post(reverse('sahne:cikis'))
        assert not Session.objects.filter(session_key=anahtar).exists()

    def test_parola_degisince_diger_oturumlar_gecersiz_olur(self, yabanci):
        a, b = istemci(yabanci), istemci(yabanci)
        yanit = a.post(reverse('sahne:parola_degistir'), {
            'old_password': PAROLA, 'new_password1': 'Yepyeni-Parola-77!', 'new_password2': 'Yepyeni-Parola-77!',
        })
        assert yanit.status_code == 302
        assert b.get(reverse('sahne:profil')).status_code == 302      # çalınmış oturum öldü
        assert a.get(reverse('sahne:profil')).status_code == 200      # değiştiren oturum yaşıyor

    def test_sifirlama_baglantisi_tek_kullanimlik(self, client, yabanci):
        uid = urlsafe_base64_encode(force_bytes(yabanci.pk))
        belirtec = default_token_generator.make_token(yabanci)
        adres = reverse('sahne:parola_sifirla_onay', args=[uid, belirtec])
        yanit = client.get(adres, follow=True)       # belirteç oturuma taşınır
        kalici = yanit.request['PATH_INFO']
        client.post(kalici, {'new_password1': 'Yepyeni-Parola-77!', 'new_password2': 'Yepyeni-Parola-77!'})
        yabanci.refresh_from_db()
        assert yabanci.check_password('Yepyeni-Parola-77!')
        tekrar = Client().get(adres, follow=True)
        assert not tekrar.context['validlink']

    def test_baskasinin_belirteci_calismaz(self, client, yabanci, oyuncu):
        uid = urlsafe_base64_encode(force_bytes(oyuncu.pk))
        belirtec = default_token_generator.make_token(yabanci)
        yanit = client.get(reverse('sahne:parola_sifirla_onay', args=[uid, belirtec]), follow=True)
        assert not yanit.context['validlink']

    def test_giris_hata_mesaji_hesap_varligini_belli_etmez(self, client, yabanci):
        var = giris_dene(client, 'yabanci', 'yanlis-parola').content.decode()
        yok = giris_dene(Client(), 'hic-yok-boyle-biri', 'yanlis-parola').content.decode()
        mesaj = re.compile(r'Lütfen doğru kullanıcı adı[^<]*')
        assert mesaj.search(var).group(0) == mesaj.search(yok).group(0)

    def test_kayitta_yetki_alanlari_atanamaz(self, client, db):
        client.post(reverse('sahne:kayit'), {
            'username': 'kurnaz', 'ad_soyad': 'Kurnaz', 'email': 'kurnaz@ornek.test',
            'password1': PAROLA, 'password2': PAROLA,
            'is_staff': 'on', 'is_superuser': 'on', 'is_active': 'on', 'groups': '1', 'rol': 'yonetmen',
        })
        u = User.objects.get(username='kurnaz')
        assert not u.is_staff and not u.is_superuser and not u.uyelikler.exists()

    def test_profilden_gizli_alanlar_degistirilemez(self, yabanci):
        c = istemci(yabanci)
        c.get(reverse('sahne:profil'))
        eski = Profil.objects.get(kullanici=yabanci).takvim_anahtari
        c.post(reverse('sahne:profil'), {
            'k-first_name': 'A', 'k-last_name': 'B', 'k-email': yabanci.email,
            'p-sahne_adi': 'X', 'p-biyografi': '', 'takvim_anahtari': 'ele-gecirildi',
            'is_staff': 'on', 'is_superuser': 'on', 'username': 'yonetici',
        })
        yabanci.refresh_from_db()
        assert Profil.objects.get(kullanici=yabanci).takvim_anahtari == eski
        assert not yabanci.is_staff and not yabanci.is_superuser and yabanci.username == 'yabanci'

    def test_davet_koduyla_katilirken_rol_secilemez(self, yabanci, topluluk):
        c = istemci(yabanci)
        c.post(reverse('sahne:topluluk_baslangic'), {
            'islem': 'katil', 'katil-kod': topluluk.davet_kodu, 'rol': 'yonetmen', 'katil-rol': 'yonetmen',
        })
        assert Uyelik.objects.get(kullanici=yabanci, topluluk=topluluk).rol == Uyelik.OYUNCU

    def test_davet_kodu_tahmini_sinirlidir(self, yabanci, topluluk):
        c = istemci(yabanci)
        for i in range(8 + 3):
            c.post(reverse('sahne:topluluk_baslangic'), {'islem': 'katil', 'katil-kod': f'YANLIS{i:02d}'})
        c.post(reverse('sahne:topluluk_baslangic'), {'islem': 'katil', 'katil-kod': topluluk.davet_kodu})
        assert not Uyelik.objects.filter(kullanici=yabanci, topluluk=topluluk).exists()

    def test_ical_belirteci_yuksek_entropili_ve_tahmin_edilemez(self, yabanci):
        c = istemci(yabanci)
        c.get(reverse('sahne:profil'))
        anahtar = Profil.objects.get(kullanici=yabanci).takvim_anahtari
        assert len(anahtar) >= 32
        bozuk = anahtar[:-1] + ('y' if anahtar.endswith('x') else 'x')   # son harf zaten 'x' olabilir (1/64)
        assert Client().get(reverse('sahne:takvim_ical', args=[bozuk])).status_code == 404
        assert Client().get(reverse('sahne:takvim_ical', args=['a' * 32])).status_code == 404

    def test_ical_yalnizca_kendi_provalarini_icerir(self, oyuncu, prova, diger):
        c = istemci(oyuncu)
        c.get(reverse('sahne:profil'))
        anahtar = Profil.objects.get(kullanici=oyuncu).takvim_anahtari
        metin = Client().get(reverse('sahne:takvim_ical', args=[anahtar])).content.decode()
        assert prova.baslik in metin and diger['prova'].baslik not in metin


# ---------------------------------------------------------------------------
# 10) E-posta
# ---------------------------------------------------------------------------
class TestEposta:
    def test_prova_basligindaki_satir_sonu_epostayi_bozmaz_ve_basliga_enjekte_edilemez(self, prova, oyuncu):
        prova.baslik = 'Prova\r\nBcc: kotu@example.com'
        prova.save()
        call_command('prova_hatirlat', '--saat', '72')
        assert len(mail.outbox) == 1, 'hatırlatma kayboldu'
        ileti = mail.outbox[0]
        assert '\n' not in ileti.subject and '\r' not in ileti.subject
        assert not ileti.bcc and not ileti.cc
