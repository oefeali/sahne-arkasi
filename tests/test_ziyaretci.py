"""Ziyaretçi modu: parolasız giriş + sunucu tarafında salt okunurluk."""
import pytest
from django.contrib.auth.models import User
from django.test import Client
from django.urls import reverse

from sahne.models import Duyuru, Mesaj, Prova, Senaryo, Topluluk, Uyelik, Yoklama
from tests.conftest import PAROLA, uye_yap


@pytest.fixture
def ziyaretci(db, topluluk, prova, senaryo, karakter, duyuru, gorev):
    u = User.objects.create(username='ziyaretci', first_name='Ziyaretçi', last_name='Hesabı')
    u.set_unusable_password()
    u.save()
    uye_yap(u, topluluk, Uyelik.YONETMEN)
    return u


@pytest.fixture
def acik(settings):
    settings.SA_ZIYARETCI_MODU = True


def zc(ziyaretci):
    c = Client()
    assert c.post(reverse('sahne:ziyaretci_girisi')).status_code == 302
    return c


class TestGiris:
    def test_mod_kapaliyken_404_ve_dugme_yok(self, client, ziyaretci, settings):
        settings.SA_ZIYARETCI_MODU = False
        assert client.post(reverse('sahne:ziyaretci_girisi')).status_code == 404
        assert 'Ziyaretçi olarak' not in client.get(reverse('sahne:giris')).content.decode()
        assert 'Ziyaretçi olarak' not in client.get(reverse('sahne:anasayfa')).content.decode()

    def test_mod_aciksa_dugmeler_gorunur(self, client, ziyaretci, acik):
        assert 'Ziyaretçi olarak gir' in client.get(reverse('sahne:giris')).content.decode()
        assert 'Ziyaretçi olarak gez' in client.get(reverse('sahne:anasayfa')).content.decode()

    def test_get_ile_girilemez(self, client, ziyaretci, acik):
        assert client.get(reverse('sahne:ziyaretci_girisi')).status_code == 405

    def test_giris_panele_gotürür_ve_serit_gorunur(self, ziyaretci, acik):
        c = zc(ziyaretci)
        yanit = c.get(reverse('sahne:dashboard'))
        assert yanit.status_code == 200
        assert 'Ziyaretçi modu' in yanit.content.decode()

    def test_serit_telefonda_tek_satir(self, ziyaretci, acik):
        # GR-05: telefonda kısa metin + "Hesap aç"; tam cümle ve uzun bağlantı geniş ekranda
        serit = zc(ziyaretci).get(reverse('sahne:dashboard')).content.decode()
        serit = serit.split('class="sa-ziyaretci-bar"', 1)[1].split('</div>\n</div>', 1)[0]
        assert 'salt okunur' in serit and 'Hesap aç' in serit
        assert 'd-none d-md-inline' in serit and serit.count(f'href="{reverse("sahne:kayit")}"') == 1

    def test_hesap_yoksa_404(self, client, db, acik):
        assert client.post(reverse('sahne:ziyaretci_girisi')).status_code == 404

    @pytest.mark.parametrize('alan', ['is_staff', 'is_superuser'])
    def test_yetkili_hesapla_ziyaretci_girisi_yapilamaz(self, client, ziyaretci, acik, alan):
        """Aynı adlı bir hesap yönetici yapılırsa düğme onu asla oturuma almaz."""
        setattr(ziyaretci, alan, True)
        ziyaretci.save()
        assert client.post(reverse('sahne:ziyaretci_girisi')).status_code == 404

    def test_parola_ile_girilemez(self, client, ziyaretci, acik):
        yanit = client.post(reverse('sahne:giris'), {'username': 'ziyaretci', 'password': PAROLA})
        assert yanit.status_code == 200 and '_auth_user_id' not in client.session


class TestSalt_Okunur:
    def test_tum_sayfalar_gezilebilir(self, ziyaretci, acik, prova, senaryo, karakter):
        c = zc(ziyaretci)
        for ad, args in [
            ('sahne:dashboard', []), ('sahne:prova_takvim', []), ('sahne:prova_listesi', []),
            ('sahne:prova_detay', [prova.pk]), ('sahne:senaryo_listesi', []),
            ('sahne:senaryo_detay', [senaryo.pk]), ('sahne:senaryo_surumler', [senaryo.pk]),
            ('sahne:karakter_agaci', []), ('sahne:karakter_detay', [karakter.pk]),
            ('sahne:gorev_panosu', []), ('sahne:duyuru_listesi', []), ('sahne:topluluk_ayarlar', []),
            ('sahne:prova_olustur', []),   # form görülebilir, kaydedilemez
            ('sahne:sohbet', []), ('sahne:sohbet_yeni', []),
        ]:
            assert c.get(reverse(ad, args=args)).status_code == 200, ad

    @pytest.mark.parametrize('ad, args, veri', [
        ('sahne:prova_olustur', [], {'baslik': 'Hile', 'tarih': '2099-01-01', 'saat': '10:00'}),
        ('sahne:senaryo_olustur', [], {'baslik': 'Hile', 'versiyon': '1.0'}),
        ('sahne:duyuru_olustur', [], {'baslik': 'Hile', 'icerik': 'x'}),
        ('sahne:gorev_olustur', [], {'baslik': 'Hile', 'kategori': 'diger', 'durum': 'yapilacak'}),
        ('sahne:topluluk_baslangic', [], {'islem': 'kur', 'kur-ad': 'Ele geçirme'}),
        ('sahne:davet_yenile', [], {}),
        ('sahne:topluluk_ayril', [], {}),
        ('sahne:topluluk_ayarlar', [], {'ad': 'Ele geçirildi'}),
        ('sahne:sohbet', [], {'metin': 'Hile'}),
    ])
    def test_yazma_istekleri_engellenir(self, ziyaretci, acik, topluluk, ad, args, veri):
        c = zc(ziyaretci)
        yanit = c.post(reverse(ad, args=args), veri)
        assert yanit.status_code == 302
        assert Prova.objects.filter(baslik='Hile').count() == 0
        assert not Senaryo.objects.filter(baslik='Hile').exists()
        assert not Duyuru.objects.filter(baslik='Hile').exists()
        assert not Mesaj.objects.exists()
        assert not Topluluk.objects.filter(ad='Ele geçirme').exists()
        topluluk.refresh_from_db()
        assert topluluk.ad == 'Kandil Sahne'
        assert Uyelik.objects.filter(kullanici=ziyaretci, topluluk=topluluk).exists()

    def test_sohbet_okuma_isareti_yazilmaz(self, ziyaretci, acik, topluluk, oyuncu):
        Mesaj.objects.create(topluluk=topluluk, yazar=oyuncu, metin='x')
        c = zc(ziyaretci)
        assert c.get(reverse('sahne:sohbet')).context['okunmamis_mesaj'] == 0   # ziyaretçiye rozet yok
        c.get(reverse('sahne:sohbet_yeni'), {'sonra': 0})
        assert Uyelik.objects.get(kullanici=ziyaretci).son_okunan_mesaj == 0

    def test_silme_ve_yoklama_engellenir(self, ziyaretci, acik, prova, senaryo, gorev):
        c = zc(ziyaretci)
        c.post(reverse('sahne:prova_sil', args=[prova.pk]))
        c.post(reverse('sahne:senaryo_sil', args=[senaryo.pk]))
        c.post(reverse('sahne:gorev_durum', args=[gorev.pk]), {'durum': 'tamam'})
        c.post(reverse('sahne:yoklama_ver', args=[prova.pk]), {'durum': 'evet'})
        assert Prova.objects.filter(pk=prova.pk).exists() and Senaryo.objects.filter(pk=senaryo.pk).exists()
        gorev.refresh_from_db()
        assert gorev.durum == 'yapilacak' and not Yoklama.objects.exists()

    @pytest.mark.parametrize('adres', ['/profil/', '/profil/sil/', '/profil/takvim-anahtari/',
                                       '/parola/degistir/', '/yonetim/'])
    def test_hesap_ve_yonetim_sayfalari_kapali(self, ziyaretci, acik, adres):
        c = zc(ziyaretci)
        assert c.get(adres).status_code == 302
        assert c.post(adres).status_code == 302

    def test_davet_kodu_gorunmez(self, ziyaretci, acik, topluluk):
        govde = zc(ziyaretci).get(reverse('sahne:topluluk_ayarlar')).content.decode()
        assert topluluk.davet_kodu not in govde

    def test_engel_mesaji_gosterilir(self, ziyaretci, acik):
        c = zc(ziyaretci)
        yanit = c.post(reverse('sahne:duyuru_olustur'), {'baslik': 'x', 'icerik': 'y'}, follow=True)
        assert 'Ziyaretçi modunda değişiklik yapılamaz' in yanit.content.decode()

    def test_engelden_sonra_ayni_sitedeki_sayfaya_doner(self, ziyaretci, acik):
        geri = 'http://testserver' + reverse('sahne:duyuru_listesi')
        yanit = zc(ziyaretci).post(reverse('sahne:duyuru_olustur'), {'baslik': 'x'}, HTTP_REFERER=geri)
        assert yanit.url == geri

    @pytest.mark.parametrize('geri', ['https://kotu.example/tuzak', '//kotu.example/tuzak', 'javascript:alert(1)'])
    def test_engelden_sonra_dis_adrese_yonlendirmez(self, ziyaretci, acik, geri):
        yanit = zc(ziyaretci).post(reverse('sahne:duyuru_olustur'), {'baslik': 'x'}, HTTP_REFERER=geri)
        assert yanit.url == reverse('sahne:dashboard')

    def test_yasak_sayfa_geri_donmez_dongu_olmaz(self, ziyaretci, acik):
        """Yasak sayfanın kendisi geri adres olsa da panele gider (yönlendirme döngüsü yok)."""
        yanit = zc(ziyaretci).get('/profil/', HTTP_REFERER='http://testserver/profil/')
        assert yanit.url == reverse('sahne:dashboard')

    def test_cikis_serbest(self, ziyaretci, acik):
        c = zc(ziyaretci)
        c.post(reverse('sahne:cikis'))
        assert '_auth_user_id' not in c.session

    def test_koruma_mod_kapaliyken_de_gecerli(self, ziyaretci, settings, topluluk):
        """Mod kapatılsa bile oturumu açık kalan ziyaretçi yazamaz."""
        settings.SA_ZIYARETCI_MODU = True
        c = zc(ziyaretci)
        settings.SA_ZIYARETCI_MODU = False
        c.post(reverse('sahne:duyuru_olustur'), {'baslik': 'Hile', 'icerik': 'x'})
        assert not Duyuru.objects.filter(baslik='Hile').exists()

    def test_diger_kullanicilar_etkilenmez(self, yonetmen_c, ziyaretci, acik):
        assert yonetmen_c.post(reverse('sahne:duyuru_olustur'), {'baslik': 'Gerçek', 'icerik': 'x'}).status_code == 302
        assert Duyuru.objects.filter(baslik='Gerçek').exists()
