"""Senaryo modülü: oluşturma, sürümleme, dosyalar, diff, geri yükleme, repliklerim."""

import pytest
from django.core.files.storage import default_storage
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse

from sahne.models import Karakter, Senaryo
from sahne.views.senaryo import sonraki_versiyon
from tests.conftest import OYUN_METNI, istemci, pdf_dosyasi


def olustur(client, **ek):
    veri = {'baslik': 'Yeni Oyun', 'versiyon': '1.0', 'icerik': 'Metin', 'ozet': ''}
    veri.update(ek)
    return client.post(reverse('sahne:senaryo_olustur'), veri)


class TestSurumNumarasi:
    @pytest.mark.parametrize('eski, yeni', [
        ('1.0', '1.1'), ('2.9', '2.10'), ('3', '4'), ('1.2.3', '1.2.4'),
        ('v3-beta', 'v3-beta.1'), ('', '1.1'),
    ])
    def test_sonraki_versiyon(self, eski, yeni):
        assert sonraki_versiyon(eski) == yeni


class TestOlusturmaVeDuzenleme:
    def test_olusturma_ilk_surumu_kaydeder(self, yonetmen_c, topluluk, yonetmen):
        olustur(yonetmen_c)
        s = Senaryo.objects.get(baslik='Yeni Oyun')
        assert s.topluluk == topluluk and s.yukleyen == yonetmen
        assert s.surumler.count() == 1 and s.surumler.first().degisiklik_notu == 'İlk sürüm'

    def test_metin_degisince_surum_otomatik_artar_ve_kaydedilir(self, yonetmen_c, senaryo):
        yanit = yonetmen_c.post(reverse('sahne:senaryo_duzenle', args=[senaryo.pk]), {
            'baslik': senaryo.baslik, 'versiyon': '1.0', 'icerik': OYUN_METNI + '\nYeni satır',
            'ozet': '', 'degisiklik_notu': 'Satır eklendi',
        })
        assert yanit.status_code == 302
        senaryo.refresh_from_db()
        assert senaryo.versiyon == '1.1'
        assert senaryo.surumler.count() == 2
        assert senaryo.surumler.first().degisiklik_notu == 'Satır eklendi'

    def test_elle_verilen_versiyon_korunur(self, yonetmen_c, senaryo):
        yonetmen_c.post(reverse('sahne:senaryo_duzenle', args=[senaryo.pk]), {
            'baslik': senaryo.baslik, 'versiyon': '5.0', 'icerik': 'Başka metin', 'ozet': '',
        })
        senaryo.refresh_from_db()
        assert senaryo.versiyon == '5.0'

    def test_degisiklik_yoksa_yeni_surum_olusmaz(self, yonetmen_c, senaryo):
        yonetmen_c.post(reverse('sahne:senaryo_duzenle', args=[senaryo.pk]), {
            'baslik': 'Yalnızca başlık değişti', 'versiyon': '1.0', 'icerik': senaryo.icerik, 'ozet': '',
        })
        senaryo.refresh_from_db()
        assert senaryo.baslik == 'Yalnızca başlık değişti'
        assert senaryo.surumler.count() == 1 and senaryo.versiyon == '1.0'

    def test_yalnizca_not_girilirse_surum_kaydedilir(self, yonetmen_c, senaryo):
        yonetmen_c.post(reverse('sahne:senaryo_duzenle', args=[senaryo.pk]), {
            'baslik': senaryo.baslik, 'versiyon': '1.0', 'icerik': senaryo.icerik,
            'ozet': '', 'degisiklik_notu': 'Yönetmen onayı',
        })
        assert senaryo.surumler.count() == 2

    def test_hatali_formda_basliktaki_kaydedilmemis_deger_gosterilmez(self, yonetmen_c, senaryo):
        yanit = yonetmen_c.post(reverse('sahne:senaryo_duzenle', args=[senaryo.pk]), {
            'baslik': '', 'versiyon': '1.0', 'icerik': 'x',
        })
        assert yanit.status_code == 200
        assert 'Senaryoyu Düzenle: Son Perde' in yanit.content.decode()

    def test_silme_karakterleri_ve_surumleri_de_siler(self, yonetmen_c, senaryo, karakter):
        yonetmen_c.post(reverse('sahne:senaryo_sil', args=[senaryo.pk]))
        assert not Senaryo.objects.filter(pk=senaryo.pk).exists()
        assert not Karakter.objects.filter(pk=karakter.pk).exists()

    def test_listede_arama(self, yonetmen_c, senaryo, topluluk):
        Senaryo.objects.create(topluluk=topluluk, baslik='Fener Bekçisi')
        govde = yonetmen_c.get(reverse('sahne:senaryo_listesi'), {'q': 'fener'}).content.decode()
        assert 'Fener Bekçisi' in govde and 'Son Perde' not in govde

    def test_liste_sayfalanir(self, yonetmen_c, topluluk):
        for i in range(14):
            Senaryo.objects.create(topluluk=topluluk, baslik=f'Oyun {i}')
        assert len(yonetmen_c.get(reverse('sahne:senaryo_listesi')).context['sayfa']) == 12
        assert len(yonetmen_c.get(reverse('sahne:senaryo_listesi'), {'sayfa': 2}).context['sayfa']) == 2


class TestDosya:
    def test_gecerli_pdf_yuklenir_ve_indirilir(self, yonetmen_c, oyuncu_c):
        olustur(yonetmen_c, dosya=pdf_dosyasi('Benim Oyunum.pdf'))
        s = Senaryo.objects.get(baslik='Yeni Oyun')
        assert s.dosya_adi == 'Benim Oyunum.pdf'
        assert s.dosya.name.startswith('senaryolar/') and 'Benim' not in s.dosya.name  # tahmin edilemez ad
        yanit = oyuncu_c.get(reverse('sahne:senaryo_dosya', args=[s.pk]))
        assert yanit.status_code == 200
        assert 'attachment' in yanit['Content-Disposition']
        assert 'Benim' in yanit['Content-Disposition']
        assert b''.join(yanit.streaming_content).startswith(b'%PDF-')

    @pytest.mark.parametrize('ad, icerik', [
        ('kotu.exe', b'MZ\x90\x00'),
        ('sayfa.html', b'<script>alert(1)</script>'),
        ('resim.svg', b'<svg onload=alert(1)>'),
        ('sahte.pdf', b'<html>pdf degil</html>'),
        ('sahte.docx', b'%PDF-1.4'),
        ('ikili.txt', b'metin\x00ikili'),
        ('uzantisiz', b'%PDF-1.4'),
    ])
    def test_tehlikeli_veya_sahte_dosyalar_reddedilir(self, yonetmen_c, ad, icerik):
        yanit = olustur(yonetmen_c, dosya=SimpleUploadedFile(ad, icerik))
        assert yanit.status_code == 200
        assert not Senaryo.objects.filter(baslik='Yeni Oyun').exists()

    def test_boyut_siniri(self, yonetmen_c, settings):
        settings.SA_MAKS_DOSYA_MB = 1
        yanit = olustur(yonetmen_c, dosya=pdf_dosyasi(boyut=1024 * 1024 + 10))
        assert yanit.status_code == 200
        assert 'en fazla 1 MB' in yanit.content.decode()

    def test_txt_ve_docx_kabul_edilir(self, yonetmen_c):
        assert olustur(yonetmen_c, baslik='A', dosya=SimpleUploadedFile('a.txt', 'düz metin'.encode())).status_code == 302
        assert olustur(yonetmen_c, baslik='B', dosya=SimpleUploadedFile('b.docx', b'PK\x03\x04xxxx')).status_code == 302

    def test_dosya_yalnizca_yetkili_uyelere_acik(self, yonetmen_c, client, oyuncu2, yabanci, diger):
        olustur(yonetmen_c, dosya=pdf_dosyasi())
        s = Senaryo.objects.get(baslik='Yeni Oyun')
        adres = reverse('sahne:senaryo_dosya', args=[s.pk])
        assert client.get(adres).status_code == 302                      # anonim → giriş
        assert istemci(yabanci).get(adres).status_code == 302            # topluluksuz → başlangıç
        assert istemci(diger['yonetmen']).get(adres).status_code == 404  # başka topluluk

    def test_media_adresi_yayinlanmaz(self, yonetmen_c, client):
        olustur(yonetmen_c, dosya=pdf_dosyasi())
        s = Senaryo.objects.get(baslik='Yeni Oyun')
        assert client.get('/' + 'media/' + s.dosya.name).status_code == 404
        assert client.get('/' + s.dosya.name).status_code == 404

    def test_dosyasiz_senaryoda_indirme_404(self, yonetmen_c, senaryo):
        assert yonetmen_c.get(reverse('sahne:senaryo_dosya', args=[senaryo.pk])).status_code == 404

    def test_diskten_kaybolan_dosya_404_verir(self, yonetmen_c):
        """Kayıt dosyayı gösterse de dosya diskte yoksa 500 değil 404 döner."""
        olustur(yonetmen_c, dosya=pdf_dosyasi())
        s = Senaryo.objects.get(baslik='Yeni Oyun')
        default_storage.delete(s.dosya.name)
        assert yonetmen_c.get(reverse('sahne:senaryo_dosya', args=[s.pk])).status_code == 404

    def test_dosya_degisince_eski_dosya_surumde_korunur(self, yonetmen_c):
        olustur(yonetmen_c, dosya=pdf_dosyasi('v1.pdf'))
        s = Senaryo.objects.get(baslik='Yeni Oyun')
        eski_yol = s.dosya.name
        yonetmen_c.post(reverse('sahne:senaryo_duzenle', args=[s.pk]), {
            'baslik': s.baslik, 'versiyon': '1.0', 'icerik': 'Metin', 'ozet': '',
            'dosya': pdf_dosyasi('v2.pdf'),
        })
        s.refresh_from_db()
        assert s.dosya.name != eski_yol and s.dosya_adi == 'v2.pdf' and s.versiyon == '1.1'
        assert default_storage.exists(eski_yol)                       # kaybolmadı
        eski_surum = s.surumler.get(versiyon='1.0')
        assert eski_surum.dosya.name == eski_yol and eski_surum.dosya_adi == 'v1.pdf'
        yanit = yonetmen_c.get(reverse('sahne:senaryo_surum_dosya', args=[s.pk, eski_surum.pk]))
        assert yanit.status_code == 200 and 'v1.pdf' in yanit['Content-Disposition']

    def test_senaryo_silinince_dosyalar_diskten_temizlenir(self, yonetmen_c, django_capture_on_commit_callbacks):
        olustur(yonetmen_c, dosya=pdf_dosyasi())
        s = Senaryo.objects.get(baslik='Yeni Oyun')
        yol = s.dosya.name
        assert default_storage.exists(yol)
        with django_capture_on_commit_callbacks(execute=True):
            s.delete()
        assert not default_storage.exists(yol)

    def test_ortak_dosya_baska_kayit_kullanirken_silinmez(self, yonetmen_c, django_capture_on_commit_callbacks):
        olustur(yonetmen_c, dosya=pdf_dosyasi())
        s = Senaryo.objects.get(baslik='Yeni Oyun')
        yol = s.dosya.name
        surum = s.surumler.first()
        with django_capture_on_commit_callbacks(execute=True):
            surum.delete()           # dosyaya hâlâ senaryo bakıyor
        assert default_storage.exists(yol)


class TestSurumlerVeGeriYukleme:
    def test_surum_listesi(self, yonetmen_c, senaryo):
        yanit = yonetmen_c.get(reverse('sahne:senaryo_surumler', args=[senaryo.pk]))
        assert yanit.status_code == 200 and yanit.context['surum_sayisi'] == 1

    def test_geri_yukleme_onay_sayfasi_gosterir_ve_degistirmez(self, yonetmen_c, senaryo):
        surum = senaryo.surumler.first()
        assert yonetmen_c.get(reverse('sahne:senaryo_surum_geri_yukle', args=[senaryo.pk, surum.pk])).status_code == 200
        assert senaryo.surumler.count() == 1

    def test_geri_yukleme_yeni_surum_olarak_kaydedilir(self, yonetmen_c, senaryo):
        eski = senaryo.surumler.first()
        yonetmen_c.post(reverse('sahne:senaryo_duzenle', args=[senaryo.pk]), {
            'baslik': senaryo.baslik, 'versiyon': '1.0', 'icerik': 'Tamamen yeni metin', 'ozet': '',
        })
        senaryo.refresh_from_db()
        assert senaryo.icerik == 'Tamamen yeni metin' and senaryo.versiyon == '1.1'
        yonetmen_c.post(reverse('sahne:senaryo_surum_geri_yukle', args=[senaryo.pk, eski.pk]))
        senaryo.refresh_from_db()
        assert senaryo.icerik == OYUN_METNI
        assert senaryo.versiyon == '1.2'
        assert senaryo.surumler.count() == 3            # geçmiş silinmedi
        assert 'geri dönüldü' in senaryo.surumler.first().degisiklik_notu

    def test_geri_yukleme_dosyayi_da_getirir(self, yonetmen_c):
        olustur(yonetmen_c, dosya=pdf_dosyasi('ilk.pdf'))
        s = Senaryo.objects.get(baslik='Yeni Oyun')
        ilk = s.surumler.first()
        yonetmen_c.post(reverse('sahne:senaryo_duzenle', args=[s.pk]), {
            'baslik': s.baslik, 'versiyon': '1.0', 'icerik': 'Metin', 'ozet': '', 'dosya': pdf_dosyasi('ikinci.pdf'),
        })
        yonetmen_c.post(reverse('sahne:senaryo_surum_geri_yukle', args=[s.pk, ilk.pk]))
        s.refresh_from_db()
        assert s.dosya_adi == 'ilk.pdf'

    def test_oyuncu_geri_yukleyemez(self, oyuncu_c, senaryo):
        surum = senaryo.surumler.first()
        oyuncu_c.post(reverse('sahne:senaryo_surum_geri_yukle', args=[senaryo.pk, surum.pk]))
        assert senaryo.surumler.count() == 1


class TestDiffSayfasi:
    def test_diff_eklenen_ve_silinen_satirlar(self, yonetmen_c, senaryo):
        yonetmen_c.post(reverse('sahne:senaryo_duzenle', args=[senaryo.pk]), {
            'baslik': senaryo.baslik, 'versiyon': '1.0',
            'icerik': OYUN_METNI.replace('Işıklar!', 'Perde!') + '\n\nDOĞAN\nGeldim.',
            'ozet': '', 'degisiklik_notu': 'değişti',
        })
        eski, yeni = senaryo.surumler.order_by('pk')
        yanit = yonetmen_c.get(reverse('sahne:senaryo_diff', args=[senaryo.pk, eski.pk, yeni.pk]))
        assert yanit.status_code == 200
        fark = yanit.context['fark']
        assert fark.eklenen == 4 and fark.silinen == 1 and fark.degisti_mi
        govde = yanit.content.decode()
        assert '<mark>Perde</mark>!' in govde and '<mark>Işıklar</mark>!' in govde

    def test_diff_xss_kacisi(self, yonetmen_c, senaryo):
        yonetmen_c.post(reverse('sahne:senaryo_duzenle', args=[senaryo.pk]), {
            'baslik': senaryo.baslik, 'versiyon': '1.0',
            'icerik': '<script>alert("xss")</script>\nİkinci', 'ozet': '', 'degisiklik_notu': 'x',
        })
        eski, yeni = senaryo.surumler.order_by('pk')
        govde = yonetmen_c.get(reverse('sahne:senaryo_diff', args=[senaryo.pk, eski.pk, yeni.pk])).content.decode()
        assert '<script>alert("xss")' not in govde
        assert '&lt;script&gt;' in govde

    def test_senaryo_detayinda_xss_kacisi(self, yonetmen_c, senaryo):
        senaryo.icerik = '<img src=x onerror=alert(1)>'
        senaryo.save()
        assert '<img src=x' not in yonetmen_c.get(reverse('sahne:senaryo_detay', args=[senaryo.pk])).content.decode()


class TestRepliklerim:
    def test_oyuncu_kendi_repliklerini_gorur(self, oyuncu_c, senaryo, karakter):
        yanit = oyuncu_c.get(reverse('sahne:senaryo_repliklerim', args=[senaryo.pk]))
        assert yanit.status_code == 200
        assert yanit.context['replik_sayisi'] == 2      # NURAY iki kez konuşuyor
        assert yanit.context['adlar'] == ['Nuray']

    def test_yalnizca_benimkiler_ve_tetik_replik(self, oyuncu_c, senaryo, karakter):
        yanit = oyuncu_c.get(reverse('sahne:senaryo_repliklerim', args=[senaryo.pk]), {'sadece': '1'})
        bloklar = yanit.context['bloklar']
        assert [b.konusmaci for b in bloklar] == ['NURAY', 'NURAY']
        assert bloklar[1].tetik == 'Perde ipsiz de açılır Nuray Hanım.'
        assert 'FERİT' not in yanit.content.decode().split('Karakter seç')[0]

    def test_tumu_gosterildiginde_digerleri_de_vardir(self, oyuncu_c, senaryo, karakter):
        bloklar = oyuncu_c.get(reverse('sahne:senaryo_repliklerim', args=[senaryo.pk])).context['bloklar']
        assert any(b.konusmaci == 'FERİT' and not b.benim for b in bloklar)

    def test_atanmis_karakteri_olmayan_uyari_gorur(self, yonetmen_c, senaryo, karakter):
        yanit = yonetmen_c.get(reverse('sahne:senaryo_repliklerim', args=[senaryo.pk]))
        assert yanit.context['adlar'] == []
        assert 'atanmış bir karakter yok' in yanit.content.decode()

    def test_yonetmen_karakter_secebilir(self, yonetmen_c, senaryo, karakter):
        yanit = yonetmen_c.get(reverse('sahne:senaryo_repliklerim', args=[senaryo.pk]), {'karakter': karakter.pk, 'sadece': '1'})
        assert yanit.context['replik_sayisi'] == 2

    def test_gecersiz_karakter_parametresi_hata_vermez(self, oyuncu_c, senaryo, karakter):
        for deger in ('abc', '99999', ''):
            assert oyuncu_c.get(reverse('sahne:senaryo_repliklerim', args=[senaryo.pk]), {'karakter': deger}).status_code == 200
