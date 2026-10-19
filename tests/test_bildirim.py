"""GR-02/03 m3: Web Push bildirimleri — abonelik, gönderim, sohbet ve prova hatırlatması tetikleri."""
import base64
import io
import threading
from datetime import timedelta

import pytest
from cryptography.hazmat.primitives.asymmetric import ec
from django.core.management import call_command
from django.db import IntegrityError
from django.urls import reverse
from django.utils import timezone
from pywebpush import WebPushException

from sahne import bildirim
from sahne.models import BildirimAboneligi, Hatirlatma, Prova
from tests.conftest import istemci, kullanici_olustur, uye_yap

FCM = 'https://fcm.googleapis.com/fcm/send/abc123'
P256DH = 'BNcRdreALRFXTkOOUHK1EtK2wtaz5Ry4YfYCA_0QTpQtUbVlUls0VJXg7A8u-Ts1XbjhazAkj7I99e8QcYP7DkM'
AUTH = 'tBHItJI5svbpez7KI4CCXg'


@pytest.fixture
def anahtarlar(settings):
    settings.SA_VAPID_ACIK = 'acik-anahtar'
    settings.SA_VAPID_GIZLI = 'gizli-anahtar'
    settings.SA_VAPID_ILETISIM = 'mailto:yonetim@ornek.com'


@pytest.fixture
def gonderilen(monkeypatch):
    """webpush yerine geçer: her çağrının (abonelik, veri, ayarlar) üçlüsünü kaydeder."""
    kayit = []
    monkeypatch.setattr(bildirim, 'webpush', lambda abonelik, veri, **ayar: kayit.append((abonelik, veri, ayar)))
    return kayit


def abone_et(kullanici, endpoint=FCM):
    return BildirimAboneligi.objects.create(kullanici=kullanici, endpoint=endpoint, p256dh=P256DH, auth=AUTH)


def abone_ol(c, endpoint=FCM, **ek):
    return c.post(reverse('sahne:bildirim_abone'), {'endpoint': endpoint, 'p256dh': P256DH, 'auth': AUTH, **ek})


class TestModel:
    def test_ayni_cihaz_iki_kez_kaydedilemez(self, oyuncu, oyuncu2):
        abone_et(oyuncu)
        with pytest.raises(IntegrityError):
            abone_et(oyuncu2)

    def test_hesap_silinince_abonelik_silinir(self, oyuncu):
        abone_et(oyuncu)
        oyuncu.delete()
        assert not BildirimAboneligi.objects.exists()


class TestAnahtar:
    def test_anahtarsiz_kapali(self, settings):
        settings.SA_VAPID_ACIK, settings.SA_VAPID_GIZLI = 'x', ''
        assert not bildirim.etkin()

    def test_komut_gecerli_p256_cifti_uretir(self):
        cikti = io.StringIO()
        call_command('bildirim_anahtari', stdout=cikti)
        satirlar = dict(s.split('=', 1) for s in cikti.getvalue().split() if '=' in s)
        cozul = lambda d: base64.urlsafe_b64decode(d + '=' * (-len(d) % 4))  # noqa: E731
        gizli = ec.derive_private_key(int.from_bytes(cozul(satirlar['SA_VAPID_GIZLI']), 'big'), ec.SECP256R1())
        acik = ec.EllipticCurvePublicKey.from_encoded_point(ec.SECP256R1(), cozul(satirlar['SA_VAPID_ACIK']))
        assert gizli.public_key().public_numbers() == acik.public_numbers()


class TestAbonelik:
    def test_uye_abone_olur_ve_birakir(self, anahtarlar, oyuncu_c, oyuncu):
        assert abone_ol(oyuncu_c).json() == {'durum': 'ok'}
        assert BildirimAboneligi.objects.get().kullanici == oyuncu
        assert oyuncu_c.post(reverse('sahne:bildirim_birak'), {'endpoint': FCM}).status_code == 200
        assert not BildirimAboneligi.objects.exists()

    def test_ayni_cihaz_yeni_hesaba_gecer(self, anahtarlar, oyuncu_c, oyuncu, oyuncu2):
        # Paylaşılan telefonda başka biri giriş yapıp bildirim açtı: cihaz artık onun
        abone_et(oyuncu2)
        abone_ol(oyuncu_c)
        assert BildirimAboneligi.objects.get().kullanici == oyuncu

    def test_baskasinin_aboneligi_birakilamaz(self, anahtarlar, oyuncu_c, oyuncu2):
        abone_et(oyuncu2)
        oyuncu_c.post(reverse('sahne:bildirim_birak'), {'endpoint': FCM})
        assert BildirimAboneligi.objects.count() == 1

    @pytest.mark.parametrize('endpoint', [
        'http://fcm.googleapis.com/fcm/send/x',            # şifresiz
        'https://169.254.169.254/latest/meta-data',         # SSRF: bulut meta verisi
        'https://localhost/x',
        'https://fcm.googleapis.com.saldirgan.com/x',       # sonek hilesi
        'https://fcm.googleapis.com@saldirgan.com/x',       # kullanıcı bilgisi hilesi
        'https://fcm.googleapis.com:8443/x',
        'https://fcm.googleapis.com:99999/x',            # geçersiz port
        'bozuk',
    ])
    def test_bilinmeyen_push_servisi_reddedilir(self, anahtarlar, oyuncu_c, endpoint):
        assert abone_ol(oyuncu_c, endpoint=endpoint).status_code == 400
        assert not BildirimAboneligi.objects.exists()

    @pytest.mark.parametrize('endpoint', [
        'https://updates.push.services.mozilla.com/wpush/v2/x',
        'https://web.push.apple.com/QGx',
        'https://wns2-par02p.notify.windows.com/w/?token=x',
    ])
    def test_bilinen_push_servisleri_kabul_edilir(self, anahtarlar, oyuncu_c, endpoint):
        assert abone_ol(oyuncu_c, endpoint=endpoint).status_code == 200

    def test_bozuk_anahtar_reddedilir(self, anahtarlar, oyuncu_c):
        assert abone_ol(oyuncu_c, p256dh='<script>').status_code == 400

    def test_kullanici_basina_en_cok_on_cihaz(self, anahtarlar, oyuncu_c, oyuncu):
        for i in range(bildirim.MAKS_CIHAZ + 2):
            abone_ol(oyuncu_c, endpoint=f'{FCM}-{i}')
        kalanlar = set(oyuncu.bildirim_abonelikleri.values_list('endpoint', flat=True))
        assert len(kalanlar) == bildirim.MAKS_CIHAZ and f'{FCM}-0' not in kalanlar

    def test_anahtarsizken_kapali(self, oyuncu_c):
        assert abone_ol(oyuncu_c).status_code == 404
        assert not BildirimAboneligi.objects.exists()

    def test_giris_ve_post_gerekir(self, anahtarlar, client, oyuncu_c):
        assert abone_ol(client).status_code == 302
        assert oyuncu_c.get(reverse('sahne:bildirim_abone')).status_code == 405


class TestGonder:
    def test_tum_cihazlara_sifreli_ileti(self, anahtarlar, gonderilen, oyuncu, oyuncu2):
        abone_et(oyuncu)
        abone_et(oyuncu, endpoint=f'{FCM}-tablet')
        abone_et(oyuncu2, endpoint=f'{FCM}-baska')
        assert bildirim.gonder([oyuncu], 'Başlık', 'Gövde', '/sohbet/', etiket='e') == 2
        abonelik, veri, ayar = gonderilen[0]
        assert abonelik == {'endpoint': FCM, 'keys': {'p256dh': P256DH, 'auth': AUTH}}
        assert '"baslik": "Başlık"' in veri and '"url": "/sohbet/"' in veri and '"etiket": "e"' in veri
        assert ayar['vapid_private_key'] == 'gizli-anahtar'
        assert ayar['vapid_claims'] == {'sub': 'mailto:yonetim@ornek.com'} and ayar['timeout']

    def test_anahtarsizken_gondermez(self, gonderilen, oyuncu):
        abone_et(oyuncu)
        assert bildirim.gonder([oyuncu], 'a', 'b', '/') == 0 and gonderilen == []

    @pytest.mark.parametrize('kod, kalir', [(410, False), (404, False), (500, True)])
    def test_olu_abonelik_silinir_digeri_kalir(self, anahtarlar, monkeypatch, oyuncu, kod, kalir):
        abone_et(oyuncu)

        def hata(*a, **k):
            raise WebPushException('olmadı', response=type('Yanit', (), {'status_code': kod})())
        monkeypatch.setattr(bildirim, 'webpush', hata)
        assert bildirim.gonder([oyuncu], 'a', 'b', '/') == 0
        assert BildirimAboneligi.objects.exists() is kalir

    def test_ag_hatasi_yukselmez(self, anahtarlar, monkeypatch, oyuncu):
        abone_et(oyuncu)
        monkeypatch.setattr(bildirim, 'webpush', lambda *a, **k: (_ for _ in ()).throw(OSError('ağ yok')))
        assert bildirim.gonder([oyuncu], 'a', 'b', '/') == 0


class HemenBiten(threading.Thread):
    """Gerçek iş parçacığı (kendi veritabanı bağlantısıyla), ama test sonucu beklemeden bitmez."""

    def start(self):
        super().start()
        self.join()


class TestSohbetBildirimi:
    @pytest.fixture
    def cagrilar(self, monkeypatch):
        kayit = []
        monkeypatch.setattr(bildirim, 'gonder', lambda kullanicilar, *a, **k: kayit.append((list(kullanicilar), a, k)))
        monkeypatch.setattr(bildirim.threading, 'Thread', HemenBiten)
        return kayit

    def test_yeni_mesaj_diger_uyelere_gider(self, anahtarlar, cagrilar, oyuncu_c, oyuncu, oyuncu2, yonetmen,
                                           django_capture_on_commit_callbacks):
        with django_capture_on_commit_callbacks(execute=True):
            oyuncu_c.post(reverse('sahne:sohbet'), {'metin': 'Yarın 19:00, ' + 'x' * 200})
        (alicilar, (baslik, govde, url), ek), = cagrilar
        assert set(alicilar) == {oyuncu2, yonetmen}   # yazar kendine bildirim almaz
        assert 'Sohbet' in baslik and govde.startswith(f'{oyuncu.profil.goruntulenecek_ad}: Yarın 19:00')
        assert len(govde) < 160 and govde.endswith('…') and url == reverse('sahne:sohbet')
        assert ek['etiket'].startswith('sohbet-')

    def test_anahtarsizken_is_parcacigi_acilmaz(self, cagrilar, oyuncu_c, django_capture_on_commit_callbacks):
        with django_capture_on_commit_callbacks(execute=True):
            oyuncu_c.post(reverse('sahne:sohbet'), {'metin': 'Selam'})
        assert cagrilar == []


class TestHatirlatmaBildirimi:
    def yakin_prova(self, topluluk, *katilimcilar):
        baslangic = timezone.localtime() + timedelta(hours=3)
        p = Prova.objects.create(topluluk=topluluk, baslik='Genel prova', yer='Ana Sahne', tarih=baslangic.date(),
                                 saat=baslangic.time().replace(second=0, microsecond=0))
        p.katilimcilar.add(*katilimcilar)
        return p

    def test_eposta_yoksa_da_bildirim_gider_tekrar_gitmez(self, anahtarlar, gonderilen, topluluk):
        epostasiz = kullanici_olustur('epostasiz', eposta=False)
        uye_yap(epostasiz, topluluk, 'oyuncu')
        abone_et(epostasiz)
        p = self.yakin_prova(topluluk, epostasiz)
        call_command('prova_hatirlat', stdout=io.StringIO())
        call_command('prova_hatirlat', stdout=io.StringIO())
        assert len(gonderilen) == 1 and Hatirlatma.objects.filter(prova=p, kullanici=epostasiz).exists()
        assert 'Genel prova' in gonderilen[0][1] and p.get_absolute_url() in gonderilen[0][1]

    def test_dry_run_bildirim_gondermez(self, anahtarlar, gonderilen, topluluk, oyuncu):
        abone_et(oyuncu)
        self.yakin_prova(topluluk, oyuncu)
        call_command('prova_hatirlat', '--dry-run', stdout=io.StringIO())
        assert gonderilen == [] and not Hatirlatma.objects.exists()


class TestArayuz:
    def test_servis_calisani_bildirimi_gosterir_ve_ayni_siteyi_acar(self, client):
        js = client.get('/sw.js').content.decode()
        assert "addEventListener('push'" in js and 'showNotification' in js
        assert "addEventListener('notificationclick'" in js and 'self.location.origin' in js

    def test_zil_dugmesi_anahtari_tasir(self, anahtarlar, oyuncu_c):
        govde = oyuncu_c.get(reverse('sahne:dashboard')).content.decode()
        assert 'data-vapid="acik-anahtar"' in govde and reverse('sahne:bildirim_abone') in govde

    def test_anahtarsiz_ya_da_ziyaretciye_anahtar_yok(self, oyuncu_c):
        assert 'data-vapid' not in oyuncu_c.get(reverse('sahne:dashboard')).content.decode()

    def test_cikista_cihaz_aboneligi_birakilir(self, oyuncu_c):
        assert 'data-cikis' in oyuncu_c.get(reverse('sahne:dashboard')).content.decode()
        with open('sahne/static/sahne/js/main.js', encoding='utf-8') as f:
            js = f.read()
        assert 'pushManager.subscribe' in js and '.unsubscribe()' in js and 'form[data-cikis]' in js


def test_ziyaretci_abone_olamaz(anahtarlar, settings, topluluk):
    settings.SA_ZIYARETCI_MODU = True
    ziyaretci = kullanici_olustur(settings.SA_ZIYARETCI_KULLANICI)
    uye_yap(ziyaretci, topluluk, 'oyuncu')
    abone_ol(istemci(ziyaretci))
    assert not BildirimAboneligi.objects.exists()
