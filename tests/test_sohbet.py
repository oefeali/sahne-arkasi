"""GR-02: topluluk sohbeti — gönderme, okuma, yeni mesaj yoklaması, silme, yalıtım ve sınırlar."""
import pytest
from django.urls import reverse

from sahne.models import Mesaj, Uyelik
from tests.conftest import istemci


def gonder(c, metin='Merhaba ekip!'):
    return c.post(reverse('sahne:sohbet'), {'metin': metin})


def mesaj(topluluk, yazar, metin='Selam'):
    return Mesaj.objects.create(topluluk=topluluk, yazar=yazar, metin=metin)


class TestGondermeOkuma:
    def test_uye_mesaj_gonderir_ve_gorur(self, oyuncu_c, oyuncu, topluluk):
        assert gonder(oyuncu_c).status_code == 302
        m = Mesaj.objects.get()
        assert (m.topluluk, m.yazar, m.metin) == (topluluk, oyuncu, 'Merhaba ekip!')
        assert 'Merhaba ekip!' in oyuncu_c.get(reverse('sahne:sohbet')).content.decode()

    def test_her_rol_yazabilir(self, yonetmen_c, oyuncu_c, teknik):
        gonder(yonetmen_c, 'yönetmen')
        gonder(oyuncu_c, 'oyuncu')
        gonder(istemci(teknik), 'teknik')
        assert Mesaj.objects.count() == 3

    @pytest.mark.parametrize('metin', ['', '   ', 'x' * (Mesaj.MAKS_UZUNLUK + 1)])
    def test_bos_veya_uzun_mesaj_reddedilir(self, oyuncu_c, metin):
        assert gonder(oyuncu_c, metin).status_code == 200
        assert not Mesaj.objects.exists()

    def test_mesaj_html_kacirilarak_gosterilir(self, oyuncu_c):
        gonder(oyuncu_c, '<script>alert(1)</script>')
        govde = oyuncu_c.get(reverse('sahne:sohbet')).content.decode()
        assert '<script>alert(1)' not in govde and '&lt;script&gt;alert(1)' in govde

    def test_hiz_siniri(self, oyuncu_c, settings):
        settings.SA_SOHBET_MAKS_DAKIKADA = 3
        for i in range(5):
            gonder(oyuncu_c, f'mesaj {i}')
        assert Mesaj.objects.count() == 3

    def test_son_mesajlar_eskiden_yeniye_listelenir(self, oyuncu_c, oyuncu, topluluk):
        for i in range(55):
            mesaj(topluluk, oyuncu, f'no-{i:02d}')
        govde = oyuncu_c.get(reverse('sahne:sohbet')).content.decode()
        assert 'no-04' not in govde and 'no-05' in govde                # son 50
        assert govde.index('no-53') < govde.index('no-54')


class TestYeniMesajlar:
    def test_yalnizca_son_gorulenden_sonrakiler_gelir(self, oyuncu_c, oyuncu, topluluk):
        eski = mesaj(topluluk, oyuncu, 'eski')
        yeni = mesaj(topluluk, oyuncu, 'yeni <b>kalın</b>')
        veri = oyuncu_c.get(reverse('sahne:sohbet_yeni'), {'sonra': eski.pk}).json()
        assert veri['son'] == yeni.pk
        assert 'yeni &lt;b&gt;' in veri['html'] and 'eski' not in veri['html']

    def test_yeni_yoksa_bos_doner(self, oyuncu_c, oyuncu, topluluk):
        m = mesaj(topluluk, oyuncu)
        assert oyuncu_c.get(reverse('sahne:sohbet_yeni'), {'sonra': m.pk}).json() == {'html': '', 'son': m.pk}

    @pytest.mark.parametrize('sonra', ['abc', '-5', '99999999999999999999999'])
    def test_gecersiz_parametre_hata_vermez(self, oyuncu_c, sonra):
        assert oyuncu_c.get(reverse('sahne:sohbet_yeni'), {'sonra': sonra}).status_code == 200

    def test_silme_dugmesi_yalnizca_yetkiliye(self, oyuncu_c, oyuncu, oyuncu2, topluluk):
        kendi = mesaj(topluluk, oyuncu, 'benim')
        baskasi = mesaj(topluluk, oyuncu2, 'onun')
        html = oyuncu_c.get(reverse('sahne:sohbet_yeni'), {'sonra': 0}).json()['html']
        assert reverse('sahne:mesaj_sil', args=[kendi.pk]) in html
        assert reverse('sahne:mesaj_sil', args=[baskasi.pk]) not in html
        assert 'csrfmiddlewaretoken' in html


class TestSilme:
    def test_yazar_kendi_mesajini_siler(self, oyuncu_c, oyuncu, topluluk):
        m = mesaj(topluluk, oyuncu)
        oyuncu_c.post(reverse('sahne:mesaj_sil', args=[m.pk]))
        assert not Mesaj.objects.exists()

    def test_baskasinin_mesajini_silemez(self, oyuncu_c, oyuncu2, topluluk):
        m = mesaj(topluluk, oyuncu2)
        oyuncu_c.post(reverse('sahne:mesaj_sil', args=[m.pk]))
        assert Mesaj.objects.filter(pk=m.pk).exists()

    def test_yonetmen_her_mesaji_siler(self, yonetmen_c, oyuncu, topluluk):
        m = mesaj(topluluk, oyuncu)
        yonetmen_c.post(reverse('sahne:mesaj_sil', args=[m.pk]))
        assert not Mesaj.objects.exists()

    def test_silme_yalnizca_post(self, oyuncu_c, oyuncu, topluluk):
        m = mesaj(topluluk, oyuncu)
        assert oyuncu_c.get(reverse('sahne:mesaj_sil', args=[m.pk])).status_code == 405

    def test_hesap_silinince_mesajlari_da_silinir(self, oyuncu, topluluk):
        mesaj(topluluk, oyuncu)
        oyuncu.delete()
        assert not Mesaj.objects.exists()


def okunmamis(c):
    return c.get(reverse('sahne:dashboard')).context['okunmamis_mesaj']


def isaret(kullanici):
    return Uyelik.objects.get(kullanici=kullanici).son_okunan_mesaj


class TestOkunmamis:
    """GR-02 kilometre taşı 2: menüde okunmamış mesaj rozeti."""

    def test_baskalarinin_yeni_mesajlari_sayilir(self, oyuncu_c, oyuncu, oyuncu2, topluluk, diger):
        mesaj(topluluk, oyuncu2, 'a')
        mesaj(topluluk, oyuncu2, 'b')
        mesaj(topluluk, oyuncu, 'kendi mesajı sayılmaz')
        mesaj(diger['topluluk'], diger['oyuncu'], 'başka topluluk sayılmaz')
        assert okunmamis(oyuncu_c) == 2
        govde = oyuncu_c.get(reverse('sahne:dashboard')).content.decode()
        assert 'okunmamış mesaj' in govde and 'data-okunmamis="2"' in govde

    def test_sohbeti_acmak_okundu_yapar(self, oyuncu_c, oyuncu, oyuncu2, topluluk):
        m = mesaj(topluluk, oyuncu2)
        yanit = oyuncu_c.get(reverse('sahne:sohbet'))
        assert yanit.context['okunmamis_mesaj'] == 0          # açılan sayfanın rozeti de sıfır
        assert isaret(oyuncu) == m.pk and okunmamis(oyuncu_c) == 0
        mesaj(topluluk, oyuncu2)
        assert okunmamis(oyuncu_c) == 1

    def test_acik_sohbetteki_yoklama_okundu_yapar(self, oyuncu_c, oyuncu, oyuncu2, topluluk):
        m = mesaj(topluluk, oyuncu2)
        oyuncu_c.get(reverse('sahne:sohbet_yeni'), {'sonra': 0})
        assert isaret(oyuncu) == m.pk

    def test_isaret_geri_gitmez(self, oyuncu_c, oyuncu, oyuncu2, topluluk):
        mesajlar = [mesaj(topluluk, oyuncu2, str(i)) for i in range(55)]
        Uyelik.objects.filter(kullanici=oyuncu).update(son_okunan_mesaj=mesajlar[-1].pk)
        oyuncu_c.get(reverse('sahne:sohbet_yeni'), {'sonra': 0})   # eski bir sekme: yalnızca ilk 50'yi alır
        assert isaret(oyuncu) == mesajlar[-1].pk

    def test_isaret_topluluk_basinadir(self, oyuncu_c, oyuncu, oyuncu2, topluluk, diger):
        uye_ikinci = Uyelik.objects.create(kullanici=oyuncu, topluluk=diger['topluluk'], rol=Uyelik.OYUNCU)
        mesaj(topluluk, oyuncu2)
        oyuncu_c.get(reverse('sahne:sohbet'))
        uye_ikinci.refresh_from_db()
        assert uye_ikinci.son_okunan_mesaj == 0


class TestYalitim:
    def test_baska_toplulugun_mesajlari_gorunmez(self, oyuncu_c, diger):
        mesaj(diger['topluluk'], diger['oyuncu'], 'gizli sohbet')
        assert 'gizli sohbet' not in oyuncu_c.get(reverse('sahne:sohbet')).content.decode()
        assert 'gizli sohbet' not in oyuncu_c.get(reverse('sahne:sohbet_yeni'), {'sonra': 0}).json()['html']

    def test_baska_toplulugun_mesaji_silinemez(self, yonetmen_c, diger):
        m = mesaj(diger['topluluk'], diger['oyuncu'])
        assert yonetmen_c.post(reverse('sahne:mesaj_sil', args=[m.pk])).status_code == 404
        assert Mesaj.objects.filter(pk=m.pk).exists()

    @pytest.mark.parametrize('ad', ['sahne:sohbet', 'sahne:sohbet_yeni'])
    def test_giris_ve_topluluk_gerekir(self, client, yabanci, ad):
        assert client.get(reverse(ad)).status_code == 302
        assert istemci(yabanci).get(reverse(ad)).status_code == 302
