"""Topluluk kurma, davet koduyla katılma, topluluk değiştirme ve üye yönetimi."""
from django.urls import reverse

from sahne.models import Profil, Topluluk, Uyelik
from tests.conftest import istemci, kullanici_olustur, uye_yap


class TestKurma:
    def test_topluluk_kurani_yonetmen_olur(self, yabanci):
        c = istemci(yabanci)
        yanit = c.post(reverse('sahne:topluluk_baslangic'), {
            'islem': 'kur', 'kur-ad': 'Yeni Sahne', 'kur-aciklama': 'Açıklama',
        })
        assert yanit.status_code == 302
        topluluk = Topluluk.objects.get(ad='Yeni Sahne')
        uyelik = Uyelik.objects.get(kullanici=yabanci, topluluk=topluluk)
        assert uyelik.rol == Uyelik.YONETMEN
        assert len(topluluk.davet_kodu) == 8
        assert c.get(reverse('sahne:dashboard')).status_code == 200  # etkin topluluk seçildi

    def test_bos_ad_reddedilir(self, yabanci):
        yanit = istemci(yabanci).post(reverse('sahne:topluluk_baslangic'), {'islem': 'kur', 'kur-ad': ''})
        assert yanit.status_code == 200
        assert not Topluluk.objects.exists()


class TestKatilma:
    def test_dogru_kodla_oyuncu_olarak_katilir(self, yabanci, topluluk):
        c = istemci(yabanci)
        yanit = c.post(reverse('sahne:topluluk_baslangic'), {
            'islem': 'katil', 'katil-kod': topluluk.davet_kodu.lower(),
        })
        assert yanit.status_code == 302
        assert Uyelik.objects.get(kullanici=yabanci, topluluk=topluluk).rol == Uyelik.OYUNCU

    def test_kod_bicimlendirmesi_toleransli(self, yabanci, topluluk):
        kod = f' {topluluk.davet_kodu[:4]}-{topluluk.davet_kodu[4:]} '.lower()
        istemci(yabanci).post(reverse('sahne:topluluk_baslangic'), {'islem': 'katil', 'katil-kod': kod})
        assert Uyelik.objects.filter(kullanici=yabanci, topluluk=topluluk).exists()

    def test_yanlis_kod_reddedilir(self, yabanci, topluluk):
        yanit = istemci(yabanci).post(reverse('sahne:topluluk_baslangic'), {
            'islem': 'katil', 'katil-kod': 'YANLIS99',
        })
        assert yanit.status_code == 200
        assert 'Geçersiz davet kodu' in yanit.content.decode()
        assert not Uyelik.objects.filter(kullanici=yabanci).exists()

    def test_kod_tahmin_denemesi_sinirlanir(self, yabanci, topluluk):
        c = istemci(yabanci)
        for i in range(8):
            c.post(reverse('sahne:topluluk_baslangic'), {'islem': 'katil', 'katil-kod': f'YANLIS{i}A'})
        # Sınır aşıldıktan sonra DOĞRU kod bile kabul edilmez
        yanit = c.post(reverse('sahne:topluluk_baslangic'), {
            'islem': 'katil', 'katil-kod': topluluk.davet_kodu,
        })
        assert yanit.status_code == 200
        assert not Uyelik.objects.filter(kullanici=yabanci).exists()

    def test_tekrar_katilmak_rolu_degistirmez(self, yonetmen, topluluk):
        istemci(yonetmen).post(reverse('sahne:topluluk_baslangic'), {
            'islem': 'katil', 'katil-kod': topluluk.davet_kodu,
        })
        assert Uyelik.objects.get(kullanici=yonetmen, topluluk=topluluk).rol == Uyelik.YONETMEN

    def test_davet_baglantisi_kodu_onceden_doldurur(self, yabanci, topluluk):
        yanit = istemci(yabanci).get(reverse('sahne:topluluga_katil', args=[topluluk.davet_kodu]))
        assert yanit.status_code == 200
        assert topluluk.davet_kodu in yanit.content.decode()

    def test_davet_baglantisi_anonimi_girise_yonlendirir(self, client, topluluk):
        yanit = client.get(reverse('sahne:topluluga_katil', args=[topluluk.davet_kodu]))
        assert yanit.status_code == 302
        assert reverse('sahne:giris') in yanit['Location']


class TestDegistirme:
    def test_topluluk_degistir(self, yonetmen, topluluk):
        ikinci = Topluluk.objects.create(ad='İkinci Sahne')
        uye_yap(yonetmen, ikinci, Uyelik.OYUNCU)
        c = istemci(yonetmen)
        c.post(reverse('sahne:topluluk_degistir'), {'topluluk': ikinci.pk})
        assert 'İkinci Sahne' in c.get(reverse('sahne:dashboard')).content.decode()

    def test_uyesi_olunmayan_topluluga_gecilemez(self, yonetmen, topluluk, diger):
        c = istemci(yonetmen)
        c.post(reverse('sahne:topluluk_degistir'), {'topluluk': diger['topluluk'].pk})
        govde = c.get(reverse('sahne:dashboard')).content.decode()
        assert 'Kandil Sahne' in govde and 'Başka Topluluk' not in govde

    def test_topluluk_degistir_get_kabul_etmez(self, yonetmen):
        assert istemci(yonetmen).get(reverse('sahne:topluluk_degistir')).status_code == 405

    def test_gecersiz_topluluk_kimligi_hata_vermez(self, yonetmen):
        yanit = istemci(yonetmen).post(reverse('sahne:topluluk_degistir'), {'topluluk': 'abc'})
        assert yanit.status_code == 302

    def test_iki_toplulukta_veri_yalitilir(self, yonetmen, topluluk, senaryo, diger):
        uye_yap(yonetmen, diger['topluluk'], Uyelik.OYUNCU)
        c = istemci(yonetmen)
        c.post(reverse('sahne:topluluk_degistir'), {'topluluk': topluluk.pk})
        assert 'Son Perde' in c.get(reverse('sahne:senaryo_listesi')).content.decode()
        c.post(reverse('sahne:topluluk_degistir'), {'topluluk': diger['topluluk'].pk})
        govde = c.get(reverse('sahne:senaryo_listesi')).content.decode()
        assert 'Gizli Oyun' in govde and 'Son Perde' not in govde
        # Aynı kullanıcı, farklı toplulukta farklı rol taşır
        assert c.get(reverse('sahne:senaryo_olustur')).status_code == 302  # orada yalnızca oyuncu


class TestUyeYonetimi:
    def test_yonetmen_rol_degistirir(self, yonetmen_c, oyuncu, topluluk):
        uyelik = Uyelik.objects.get(kullanici=oyuncu, topluluk=topluluk)
        yonetmen_c.post(reverse('sahne:uye_rol', args=[uyelik.pk]), {'rol': 'teknik'})
        uyelik.refresh_from_db()
        assert uyelik.rol == 'teknik'

    def test_gecersiz_rol_reddedilir(self, yonetmen_c, oyuncu, topluluk):
        uyelik = Uyelik.objects.get(kullanici=oyuncu, topluluk=topluluk)
        yonetmen_c.post(reverse('sahne:uye_rol', args=[uyelik.pk]), {'rol': 'superuser'})
        uyelik.refresh_from_db()
        assert uyelik.rol == 'oyuncu'

    def test_oyuncu_rol_degistiremez_kendini_yukseltemez(self, oyuncu_c, oyuncu, topluluk):
        uyelik = Uyelik.objects.get(kullanici=oyuncu, topluluk=topluluk)
        oyuncu_c.post(reverse('sahne:uye_rol', args=[uyelik.pk]), {'rol': 'yonetmen'})
        uyelik.refresh_from_db()
        assert uyelik.rol == 'oyuncu'

    def test_son_yonetmen_dusurulemez(self, yonetmen_c, yonetmen, topluluk):
        uyelik = Uyelik.objects.get(kullanici=yonetmen, topluluk=topluluk)
        yonetmen_c.post(reverse('sahne:uye_rol', args=[uyelik.pk]), {'rol': 'oyuncu'})
        uyelik.refresh_from_db()
        assert uyelik.rol == 'yonetmen'

    def test_iki_yonetmenden_biri_dusurulebilir(self, yonetmen_c, yonetmen2, topluluk):
        uyelik = Uyelik.objects.get(kullanici=yonetmen2, topluluk=topluluk)
        yonetmen_c.post(reverse('sahne:uye_rol', args=[uyelik.pk]), {'rol': 'oyuncu'})
        uyelik.refresh_from_db()
        assert uyelik.rol == 'oyuncu'

    def test_uye_cikar(self, yonetmen_c, oyuncu, topluluk):
        uyelik = Uyelik.objects.get(kullanici=oyuncu, topluluk=topluluk)
        yonetmen_c.post(reverse('sahne:uye_cikar', args=[uyelik.pk]))
        assert not Uyelik.objects.filter(pk=uyelik.pk).exists()

    def test_yonetmen_kendini_cikaramaz(self, yonetmen_c, yonetmen, topluluk):
        uyelik = Uyelik.objects.get(kullanici=yonetmen, topluluk=topluluk)
        yonetmen_c.post(reverse('sahne:uye_cikar', args=[uyelik.pk]))
        assert Uyelik.objects.filter(pk=uyelik.pk).exists()

    def test_oyuncu_uye_cikaramaz(self, oyuncu_c, oyuncu2, topluluk):
        uyelik = Uyelik.objects.get(kullanici=oyuncu2, topluluk=topluluk)
        oyuncu_c.post(reverse('sahne:uye_cikar', args=[uyelik.pk]))
        assert Uyelik.objects.filter(pk=uyelik.pk).exists()

    def test_davet_kodu_yenilenince_eskisi_gecersiz(self, yonetmen_c, yabanci, topluluk):
        eski = topluluk.davet_kodu
        yonetmen_c.post(reverse('sahne:davet_yenile'))
        topluluk.refresh_from_db()
        assert topluluk.davet_kodu != eski
        istemci(yabanci).post(reverse('sahne:topluluk_baslangic'), {'islem': 'katil', 'katil-kod': eski})
        assert not Uyelik.objects.filter(kullanici=yabanci).exists()

    def test_oyuncu_davet_kodunu_yenileyemez(self, oyuncu_c, topluluk):
        eski = topluluk.davet_kodu
        oyuncu_c.post(reverse('sahne:davet_yenile'))
        topluluk.refresh_from_db()
        assert topluluk.davet_kodu == eski

    def test_topluluk_bilgilerini_yonetmen_gunceller(self, yonetmen_c, topluluk):
        yonetmen_c.post(reverse('sahne:topluluk_ayarlar'), {'ad': 'Yeni Ad', 'aciklama': 'x'})
        topluluk.refresh_from_db()
        assert topluluk.ad == 'Yeni Ad'


class TestAyrilma:
    def test_uye_ayrilir(self, oyuncu_c, oyuncu, yonetmen, topluluk):
        oyuncu_c.post(reverse('sahne:topluluk_ayril'))
        assert not Uyelik.objects.filter(kullanici=oyuncu, topluluk=topluluk).exists()
        assert Topluluk.objects.filter(pk=topluluk.pk).exists()

    def test_tek_yonetmen_baska_uyeler_varken_ayrilamaz(self, yonetmen_c, yonetmen, oyuncu, topluluk):
        yonetmen_c.post(reverse('sahne:topluluk_ayril'))
        assert Uyelik.objects.filter(kullanici=yonetmen, topluluk=topluluk).exists()

    def test_son_uye_ayrilinca_topluluk_silinir(self, yonetmen_c, topluluk, senaryo):
        yonetmen_c.post(reverse('sahne:topluluk_ayril'))
        assert not Topluluk.objects.filter(pk=topluluk.pk).exists()

    def test_ayrilan_ikinci_topluluga_duser(self, yonetmen, topluluk):
        ikinci = Topluluk.objects.create(ad='İkinci')
        uye_yap(yonetmen, ikinci, Uyelik.OYUNCU)
        c = istemci(yonetmen)
        c.post(reverse('sahne:topluluk_degistir'), {'topluluk': ikinci.pk})
        c.post(reverse('sahne:topluluk_ayril'))
        assert 'Kandil Sahne' in c.get(reverse('sahne:dashboard')).content.decode()


class TestMiddleware:
    def test_profilsiz_hesap_kendini_onarir(self, yonetmen, topluluk):
        """Regresyon: profili olmayan (eski/yarım) hesapla giriş 500 vermemeli."""
        Profil.objects.filter(kullanici=yonetmen).delete()
        c = istemci(yonetmen)
        yanit = c.get(reverse('sahne:dashboard'))
        assert yanit.status_code == 200
        assert 'Merhaba' in yanit.content.decode()
        assert Profil.objects.filter(kullanici=yonetmen).exists()

    def test_profilsiz_ve_topluluksuz_hesap_baslangica_yonlenir(self, yabanci):
        Profil.objects.filter(kullanici=yabanci).delete()
        yanit = istemci(yabanci).get(reverse('sahne:dashboard'))
        assert yanit.status_code == 302
        assert Profil.objects.filter(kullanici=yabanci).exists()

    def test_gecersiz_oturum_kimligi_ilk_uyeligi_secer(self, yonetmen, topluluk):
        c = istemci(yonetmen)
        oturum = c.session
        oturum['aktif_topluluk_id'] = 99999
        oturum.save()
        assert 'Kandil Sahne' in c.get(reverse('sahne:dashboard')).content.decode()

    def test_kullanici_baska_kullanicinin_uyeligini_secemez(self, yonetmen, topluluk):
        yabanci = kullanici_olustur('kimse')
        c = istemci(yabanci)
        oturum = c.session
        oturum['aktif_topluluk_id'] = topluluk.pk  # üyesi değil
        oturum.save()
        yanit = c.get(reverse('sahne:dashboard'))
        assert yanit.status_code == 302  # topluluğu yok → başlangıç sayfası
