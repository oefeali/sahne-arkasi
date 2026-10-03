"""Kayıt, giriş (kaba kuvvet koruması), çıkış, parola sıfırlama, profil ve hesap silme."""
import re

import pytest
from django.contrib.auth.models import User
from django.core import mail
from django.urls import reverse

from sahne.models import Topluluk, Uyelik
from tests.conftest import PAROLA, istemci, kullanici_olustur, uye_yap

KAYIT = {
    'username': 'yeni', 'ad_soyad': 'Yeni Kullanıcı', 'email': 'yeni@ornek.test',
    'password1': 'Cok-guclu-parola-1', 'password2': 'Cok-guclu-parola-1',
}


class TestKayit:
    def test_kayit_basarili_ve_topluluk_baslangicina_yonlendirir(self, client, db):
        yanit = client.post(reverse('sahne:kayit'), KAYIT)
        assert yanit.status_code == 302
        assert yanit['Location'] == reverse('sahne:topluluk_baslangic')
        user = User.objects.get(username='yeni')
        assert user.first_name == 'Yeni' and user.last_name == 'Kullanıcı'
        assert user.profil.sahne_adi == 'Yeni Kullanıcı'
        assert '_auth_user_id' in client.session

    def test_kayitta_rol_secilemez_ve_hicbir_yetki_verilmez(self, client, db):
        """Eski sürümdeki 'kendini yönetmen yap' açığının regresyon testi."""
        client.post(reverse('sahne:kayit'), {**KAYIT, 'rol': 'yonetmen'})
        user = User.objects.get(username='yeni')
        assert not user.uyelikler.exists()
        assert not user.is_staff and not user.is_superuser
        assert client.get(reverse('sahne:prova_olustur')).status_code == 302

    def test_e_posta_zorunlu(self, client, db):
        veri = {**KAYIT, 'email': ''}
        yanit = client.post(reverse('sahne:kayit'), veri)
        assert yanit.status_code == 200
        assert not User.objects.filter(username='yeni').exists()

    def test_e_posta_benzersiz_buyuk_kucuk_harf_duyarsiz(self, client, db):
        kullanici_olustur('mevcut')  # mevcut@ornek.test
        yanit = client.post(reverse('sahne:kayit'), {**KAYIT, 'email': 'MEVCUT@ornek.TEST'})
        assert yanit.status_code == 200
        assert 'email' in yanit.context['form'].errors

    def test_zayif_parola_reddedilir(self, client, db):
        yanit = client.post(reverse('sahne:kayit'), {**KAYIT, 'password1': '12345678', 'password2': '12345678'})
        assert yanit.status_code == 200
        assert not User.objects.filter(username='yeni').exists()

    def test_kayit_atomik_profil_adimi_patlarsa_kullanici_kalmaz(self, client, db, monkeypatch):
        """Regresyon: yarım kalan kayıt, profilsiz 'hayalet' bir kullanıcı bırakmamalı."""
        from sahne.models import Profil

        def patla(*a, **k):
            raise RuntimeError('profil kaydı başarısız')

        monkeypatch.setattr(Profil, 'save', patla)
        with pytest.raises(RuntimeError):
            client.post(reverse('sahne:kayit'), KAYIT)
        monkeypatch.undo()
        assert not User.objects.filter(username='yeni').exists()

    def test_giris_yapmis_kullanici_kayit_sayfasindan_panele_gider(self, yabanci):
        assert istemci(yabanci).get(reverse('sahne:kayit')).status_code == 302

    def test_kayit_sonrasi_guvenli_next(self, client, db):
        yanit = client.post(reverse('sahne:kayit'), {**KAYIT, 'next': '/katil/ABCD2345/'})
        assert yanit['Location'] == '/katil/ABCD2345/'

    def test_kayit_disari_yonlendirmez(self, client, db):
        yanit = client.post(reverse('sahne:kayit'), {**KAYIT, 'next': 'https://kotu.example/'})
        assert yanit['Location'] == reverse('sahne:topluluk_baslangic')


class TestGiris:
    def test_giris_basarili(self, client, yabanci):
        yanit = client.post(reverse('sahne:giris'), {'username': 'yabanci', 'password': PAROLA})
        assert yanit.status_code == 302

    def test_hatali_giris_mesaj_gosterir(self, client, yabanci):
        yanit = client.post(reverse('sahne:giris'), {'username': 'yabanci', 'password': 'yanlis'})
        assert yanit.status_code == 200
        assert 'hatalı' in yanit.content.decode().lower() or 'doğru' in yanit.content.decode().lower()

    def test_kaba_kuvvet_kilidi(self, client, yabanci, settings):
        settings.SA_GIRIS_MAKS_DENEME = 3
        for _ in range(3):
            client.post(reverse('sahne:giris'), {'username': 'yabanci', 'password': 'yanlis'})
        # Doğru parola bile kilitliyken reddedilir
        yanit = client.post(reverse('sahne:giris'), {'username': 'yabanci', 'password': PAROLA})
        assert yanit.status_code == 200
        assert 'Çok fazla' in yanit.content.decode()
        assert '_auth_user_id' not in client.session

    def test_kilit_yalnizca_ilgili_kullaniciyi_etkiler(self, client, yabanci, settings):
        settings.SA_GIRIS_MAKS_DENEME = 2
        kullanici_olustur('baska')
        for _ in range(2):
            client.post(reverse('sahne:giris'), {'username': 'yabanci', 'password': 'yanlis'})
        yanit = client.post(reverse('sahne:giris'), {'username': 'baska', 'password': PAROLA})
        assert yanit.status_code == 302

    def test_basarili_giris_sayaci_sifirlar(self, client, yabanci, settings):
        settings.SA_GIRIS_MAKS_DENEME = 3
        for _ in range(2):
            client.post(reverse('sahne:giris'), {'username': 'yabanci', 'password': 'yanlis'})
        client.post(reverse('sahne:giris'), {'username': 'yabanci', 'password': PAROLA})
        client.post(reverse('sahne:cikis'))
        for _ in range(2):
            client.post(reverse('sahne:giris'), {'username': 'yabanci', 'password': 'yanlis'})
        yanit = client.post(reverse('sahne:giris'), {'username': 'yabanci', 'password': PAROLA})
        assert yanit.status_code == 302

    def test_next_parametresi_dis_siteye_yonlendirmez(self, client, yabanci):
        yanit = client.post(reverse('sahne:giris'), {
            'username': 'yabanci', 'password': PAROLA, 'next': 'https://kotu.example/',
        })
        assert 'kotu.example' not in yanit['Location']


class TestCikis:
    def test_cikis_get_ile_calismaz(self, yabanci):
        c = istemci(yabanci)
        assert c.get(reverse('sahne:cikis')).status_code == 405
        assert '_auth_user_id' in c.session

    def test_cikis_post_ile_calisir(self, yabanci):
        c = istemci(yabanci)
        assert c.post(reverse('sahne:cikis')).status_code == 302
        assert '_auth_user_id' not in c.session


class TestParolaSifirlama:
    def test_sifirlama_epostasi_gonderilir_ve_baglanti_calisir(self, client, yabanci):
        client.post(reverse('sahne:parola_sifirla'), {'email': yabanci.email})
        assert len(mail.outbox) == 1
        baglanti = re.search(r'http://testserver(\S+)', mail.outbox[0].body).group(1)
        yanit = client.get(baglanti, follow=True)
        assert yanit.status_code == 200
        son = yanit.redirect_chain[-1][0]
        yanit = client.post(son, {'new_password1': 'Yepyeni-parola-77', 'new_password2': 'Yepyeni-parola-77'})
        assert yanit.status_code == 302
        yabanci.refresh_from_db()
        assert yabanci.check_password('Yepyeni-parola-77')

    def test_kayitsiz_eposta_bilgi_sizdirmaz(self, client, db):
        yanit = client.post(reverse('sahne:parola_sifirla'), {'email': 'yok@ornek.test'})
        assert yanit.status_code == 302  # aynı "gönderildi" sayfası
        assert mail.outbox == []

    def test_istek_sinirlamasi(self, client, yabanci):
        for _ in range(5):
            client.post(reverse('sahne:parola_sifirla'), {'email': yabanci.email})
        yanit = client.post(reverse('sahne:parola_sifirla'), {'email': yabanci.email})
        assert yanit.status_code == 200
        assert 'Çok fazla' in yanit.content.decode()
        assert len(mail.outbox) == 5

    def test_parola_degistir(self, yabanci):
        c = istemci(yabanci)
        yanit = c.post(reverse('sahne:parola_degistir'), {
            'old_password': PAROLA, 'new_password1': 'Baska-guclu-parola-9', 'new_password2': 'Baska-guclu-parola-9',
        })
        assert yanit.status_code == 302
        yabanci.refresh_from_db()
        assert yabanci.check_password('Baska-guclu-parola-9')


class TestProfil:
    def test_profil_guncelle(self, yabanci):
        c = istemci(yabanci)
        yanit = c.post(reverse('sahne:profil'), {
            'k-first_name': 'Yeni', 'k-last_name': 'Ad', 'k-email': 'yeniadres@ornek.test',
            'p-sahne_adi': 'Sahne Adı', 'p-biyografi': 'Merhaba',
        })
        assert yanit.status_code == 302
        yabanci.refresh_from_db()
        assert yabanci.email == 'yeniadres@ornek.test'
        assert yabanci.profil.sahne_adi == 'Sahne Adı'

    def test_baska_hesabin_e_postasi_kullanilamaz(self, yabanci, oyuncu):
        yanit = istemci(yabanci).post(reverse('sahne:profil'), {
            'k-first_name': 'A', 'k-last_name': 'B', 'k-email': oyuncu.email,
            'p-sahne_adi': '', 'p-biyografi': '',
        })
        assert yanit.status_code == 200
        assert 'email' in yanit.context['kullanici_formu'].errors

    def test_takvim_anahtari_uretilir_ve_yenilenir(self, yabanci):
        c = istemci(yabanci)
        c.get(reverse('sahne:profil'))
        yabanci.profil.refresh_from_db()
        eski = yabanci.profil.takvim_anahtari
        assert eski
        c.post(reverse('sahne:takvim_anahtari_yenile'))
        yabanci.profil.refresh_from_db()
        assert yabanci.profil.takvim_anahtari != eski


class TestHesapSilme:
    def test_yanlis_parola_ile_silinmez(self, yabanci):
        istemci(yabanci).post(reverse('sahne:hesap_sil'), {'parola': 'yanlis'})
        assert User.objects.filter(pk=yabanci.pk).exists()

    def test_dogru_parola_ile_silinir(self, yabanci):
        c = istemci(yabanci)
        yanit = c.post(reverse('sahne:hesap_sil'), {'parola': PAROLA})
        assert yanit.status_code == 302
        assert not User.objects.filter(pk=yabanci.pk).exists()

    def test_tek_yonetmen_ve_baska_uyeler_varsa_engellenir(self, yonetmen, oyuncu):
        yanit = istemci(yonetmen).post(reverse('sahne:hesap_sil'), {'parola': PAROLA})
        assert yanit.status_code == 200
        assert User.objects.filter(pk=yonetmen.pk).exists()

    def test_yonetmen_devrettikten_sonra_silebilir(self, yonetmen, yonetmen2):
        istemci(yonetmen).post(reverse('sahne:hesap_sil'), {'parola': PAROLA})
        assert not User.objects.filter(pk=yonetmen.pk).exists()

    def test_tek_uyeli_topluluk_icerigiyle_silinir(self, topluluk, yonetmen, senaryo):
        istemci(yonetmen).post(reverse('sahne:hesap_sil'), {'parola': PAROLA})
        assert not Topluluk.objects.filter(pk=topluluk.pk).exists()

    def test_diger_kullanicilari_ve_topluluklari_etkilemez(self, yonetmen, yonetmen2, oyuncu, topluluk):
        istemci(yonetmen).post(reverse('sahne:hesap_sil'), {'parola': PAROLA})
        assert Topluluk.objects.filter(pk=topluluk.pk).exists()
        assert Uyelik.objects.filter(kullanici=oyuncu).exists()

    def test_baska_toplulukta_yalniz_uye_olmak_engellemez(self, yonetmen, yonetmen2, oyuncu, db):
        ikinci = Topluluk.objects.create(ad='İkinci')
        uye_yap(yonetmen, ikinci, Uyelik.OYUNCU)
        istemci(yonetmen).post(reverse('sahne:hesap_sil'), {'parola': PAROLA})
        assert not Topluluk.objects.filter(pk=ikinci.pk).exists()  # üyesiz kaldı → silindi
