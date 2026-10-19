"""Prova planlama, çakışma denetimi, tekrar, yoklama (RSVP), takvim ve iCal."""
from datetime import time, timedelta

import pytest
from django.urls import reverse
from django.utils import timezone

from sahne.models import Karakter, Prova, Senaryo, Yoklama
from tests.conftest import istemci


def gun(fark):
    return timezone.localdate() + timedelta(days=fark)


def form(**ek):
    veri = {
        'baslik': 'Yeni prova', 'tarih': gun(3).isoformat(), 'saat': '19:00',
        'bitis_saati': '21:00', 'yer': 'Ana Sahne', 'aciklama': '', 'tekrar_hafta': 0,
    }
    veri.update(ek)
    return veri


class TestModel:
    def test_bitis_saati_varsa_kullanilir(self, prova):
        assert prova.bitis.hour == 21

    def test_bitis_saati_yoksa_varsayilan_sure(self, prova):
        prova.bitis_saati = None
        assert prova.bitis - prova.baslangic == timedelta(hours=2)

    def test_yaklasiyor_ve_gecti_mi(self, prova, gecmis_prova):
        assert prova.yaklasiyor_mu and not prova.gecti_mi
        assert gecmis_prova.gecti_mi and not gecmis_prova.yaklasiyor_mu

    def test_uzak_gelecek_yaklasan_degildir(self, topluluk, yonetmen):
        p = Prova.objects.create(topluluk=topluluk, baslik='Uzak', tarih=gun(20), saat=time(10, 0))
        assert not p.yaklasiyor_mu


class TestSahneKadrosu:
    """GR-01: prova formu, seçilen sahnede konuşan karakterlerin oyuncularını önerir."""

    def sahne_verisi(self, c, url=None):
        yanit = c.get(url or reverse('sahne:prova_olustur'))
        assert b'id="sahne-verisi"' in yanit.content and b'id="sahneSec"' in yanit.content
        return yanit.context['form'].sahne_verisi()

    def test_sahnedeki_karakterlerin_oyunculari_onerilir(self, yonetmen_c, senaryo, karakter, oyuncu2):
        Karakter.objects.create(senaryo=senaryo, ad='Ferit', oyuncu=oyuncu2)
        Karakter.objects.create(senaryo=senaryo, ad='Kemal')           # henüz oyuncusu yok
        assert self.sahne_verisi(yonetmen_c) == {senaryo.pk: [{
            'baslik': '1. PERDE — 1. SAHNE',
            'oyuncular': [karakter.oyuncu_id, oyuncu2.pk],
            'oyuncusuz': ['Kemal'],
        }]}

    def test_karakteri_olmayan_konusmaci_oyuncusuz_sayilir(self, yonetmen_c, senaryo, karakter):
        sahne = self.sahne_verisi(yonetmen_c)[senaryo.pk][0]
        assert sahne['oyuncular'] == [karakter.oyuncu_id]
        assert sahne['oyuncusuz'] == ['FERİT', 'KEMAL']

    def test_kadroda_secilemeyen_uye_onerilmez(self, yonetmen_c, yonetmen, senaryo):
        Karakter.objects.create(senaryo=senaryo, ad='Nuray', oyuncu=yonetmen)  # yönetmenler katılımcı listesinde yok
        assert self.sahne_verisi(yonetmen_c)[senaryo.pk][0]['oyuncular'] == []

    def test_metinsiz_ve_basliksiz_senaryolar_atlanir(self, yonetmen_c, topluluk):
        Senaryo.objects.create(topluluk=topluluk, baslik='Yalnız dosya', icerik='')
        Senaryo.objects.create(topluluk=topluluk, baslik='Başlıksız', icerik='AYŞE\nMerhaba.\n\nMEHMET\nSelam.')
        assert self.sahne_verisi(yonetmen_c) == {}

    def test_baska_toplulugun_senaryosu_gorunmez(self, yonetmen_c, senaryo, diger):
        veri = self.sahne_verisi(yonetmen_c)
        assert senaryo.pk in veri and diger['senaryo'].pk not in veri

    def test_duzenleme_formunda_da_var(self, yonetmen_c, prova, karakter):
        url = reverse('sahne:prova_duzenle', args=[prova.pk])
        assert self.sahne_verisi(yonetmen_c, url)[prova.senaryo_id][0]['oyuncular'] == [karakter.oyuncu_id]


class TestSahneKaydi:
    """GR-01 kilometre taşı 2: prova, çalışılacak sahneyi hatırlar."""

    SAHNE = '1. PERDE — 1. SAHNE'

    def test_sahne_kaydedilir_ve_gosterilir(self, yonetmen_c, senaryo, oyuncu):
        yonetmen_c.post(reverse('sahne:prova_olustur'),
                        form(senaryo=senaryo.pk, sahne=self.SAHNE, katilimcilar=[oyuncu.pk]))
        p = Prova.objects.get(baslik='Yeni prova')
        assert p.sahne == self.SAHNE
        assert self.SAHNE in istemci(oyuncu).get(p.get_absolute_url()).content.decode()
        assert self.SAHNE in istemci(oyuncu).get(reverse('sahne:prova_listesi')).content.decode()

    def test_haftalik_tekrarda_sahne_kopyalanir(self, yonetmen_c, senaryo):
        yonetmen_c.post(reverse('sahne:prova_olustur'), form(tekrar_hafta=2, senaryo=senaryo.pk, sahne=self.SAHNE))
        assert list(Prova.objects.values_list('sahne', flat=True)) == [self.SAHNE] * 3

    def test_duzenleme_formu_kayitli_sahneyi_secili_getirir(self, yonetmen_c, prova):
        prova.sahne = self.SAHNE
        prova.save()
        govde = yonetmen_c.get(reverse('sahne:prova_duzenle', args=[prova.pk])).content.decode()
        assert f'<option value="{self.SAHNE}" selected>' in govde     # JS olmadan kaydetmek sahneyi silmez

    def test_sahnesiz_prova_eskisi_gibi(self, yonetmen_c):
        yonetmen_c.post(reverse('sahne:prova_olustur'), form())
        assert Prova.objects.get(baslik='Yeni prova').sahne == ''

    def test_cok_uzun_sahne_reddedilir(self, yonetmen_c):
        yanit = yonetmen_c.post(reverse('sahne:prova_olustur'), form(sahne='x' * 201))
        assert yanit.status_code == 200 and 'sahne' in yanit.context['form'].errors


class TestOlusturma:
    def test_yonetmen_prova_olusturur(self, yonetmen_c, yonetmen, oyuncu, topluluk):
        yanit = yonetmen_c.post(reverse('sahne:prova_olustur'), form(katilimcilar=[oyuncu.pk]))
        assert yanit.status_code == 302
        p = Prova.objects.get(baslik='Yeni prova')
        assert p.topluluk == topluluk and p.olusturan == yonetmen
        assert list(p.katilimcilar.all()) == [oyuncu]

    def test_bitis_baslangictan_sonra_olmali(self, yonetmen_c):
        yanit = yonetmen_c.post(reverse('sahne:prova_olustur'), form(bitis_saati='18:00'))
        assert yanit.status_code == 200
        assert 'bitis_saati' in yanit.context['form'].errors

    def test_gecmis_tarihe_prova_eklenemez(self, yonetmen_c):
        yanit = yonetmen_c.post(reverse('sahne:prova_olustur'), form(tarih=gun(-1).isoformat()))
        assert yanit.status_code == 200
        assert 'tarih' in yanit.context['form'].errors

    def test_gecmis_prova_duzenlenebilir(self, yonetmen_c, gecmis_prova):
        yanit = yonetmen_c.post(
            reverse('sahne:prova_duzenle', args=[gecmis_prova.pk]),
            form(baslik='Düzeltildi', tarih=gecmis_prova.tarih.isoformat()),
        )
        assert yanit.status_code == 302
        gecmis_prova.refresh_from_db()
        assert gecmis_prova.baslik == 'Düzeltildi'

    def test_haftalik_tekrar_seri_olusturur(self, yonetmen_c, oyuncu):
        yonetmen_c.post(reverse('sahne:prova_olustur'), form(tekrar_hafta=3, katilimcilar=[oyuncu.pk]))
        seri = Prova.objects.filter(baslik='Yeni prova').order_by('tarih')
        assert seri.count() == 4
        assert [p.tarih for p in seri] == [gun(3 + 7 * i) for i in range(4)]
        assert all(list(p.katilimcilar.all()) == [oyuncu] for p in seri)

    def test_zorunlu_alanlar(self, yonetmen_c):
        yanit = yonetmen_c.post(reverse('sahne:prova_olustur'), {'baslik': ''})
        assert yanit.status_code == 200
        assert Prova.objects.count() == 0

    def test_silme_onay_ister_ve_siler(self, yonetmen_c, prova):
        assert yonetmen_c.get(reverse('sahne:prova_sil', args=[prova.pk])).status_code == 200
        assert Prova.objects.filter(pk=prova.pk).exists()
        yonetmen_c.post(reverse('sahne:prova_sil', args=[prova.pk]))
        assert not Prova.objects.filter(pk=prova.pk).exists()


class TestCakisma:
    def test_ayni_mekan_ve_saatte_cakisma_engellenir(self, yonetmen_c, prova):
        yanit = yonetmen_c.post(reverse('sahne:prova_olustur'), form(
            tarih=prova.tarih.isoformat(), saat='20:00', bitis_saati='22:00', yer='ana sahne',
        ))
        assert yanit.status_code == 200
        assert 'Çakışma' in yanit.content.decode()
        assert Prova.objects.count() == 1

    def test_ayni_oyuncu_cakismasi_engellenir(self, yonetmen_c, prova, oyuncu):
        yanit = yonetmen_c.post(reverse('sahne:prova_olustur'), form(
            tarih=prova.tarih.isoformat(), yer='Stüdyo B', katilimcilar=[oyuncu.pk],
        ))
        assert yanit.status_code == 200
        assert 'aynı oyuncular' in yanit.content.decode()

    def test_cakismaya_ragmen_kaydet_secenegi(self, yonetmen_c, prova):
        yanit = yonetmen_c.post(reverse('sahne:prova_olustur'), form(
            tarih=prova.tarih.isoformat(), yer='Ana Sahne', cakismayi_yoksay='on',
        ))
        assert yanit.status_code == 302
        assert Prova.objects.count() == 2

    def test_ardisik_saatler_cakismaz(self, yonetmen_c, prova):
        yanit = yonetmen_c.post(reverse('sahne:prova_olustur'), form(
            tarih=prova.tarih.isoformat(), saat='21:00', bitis_saati='22:30', yer='Ana Sahne',
        ))
        assert yanit.status_code == 302

    def test_farkli_gun_cakismaz(self, yonetmen_c, prova):
        yanit = yonetmen_c.post(reverse('sahne:prova_olustur'), form(
            tarih=(prova.tarih + timedelta(days=1)).isoformat(), yer='Ana Sahne',
        ))
        assert yanit.status_code == 302

    def test_duzenlerken_kendisiyle_cakismaz(self, yonetmen_c, prova, oyuncu):
        yanit = yonetmen_c.post(reverse('sahne:prova_duzenle', args=[prova.pk]), form(
            tarih=prova.tarih.isoformat(), yer='Ana Sahne', katilimcilar=[oyuncu.pk],
        ))
        assert yanit.status_code == 302

    def test_tekrar_serisindeki_cakisma_yakalanir(self, yonetmen_c, prova):
        # 1 hafta sonrasına mevcut bir prova koy; 2 haftalık seri buna çarpmalı
        Prova.objects.create(
            topluluk=prova.topluluk, baslik='Sonraki hafta', tarih=gun(3 + 7),
            saat=time(19, 0), bitis_saati=time(21, 0), yer='Stüdyo Z',
        )
        yanit = yonetmen_c.post(reverse('sahne:prova_olustur'), form(tekrar_hafta=2, yer='Stüdyo Z'))
        assert yanit.status_code == 200
        assert Prova.objects.filter(baslik='Yeni prova').count() == 0


class TestYoklama:
    def test_katilimci_yanit_verir_ve_gunceller(self, oyuncu_c, oyuncu, prova):
        oyuncu_c.post(reverse('sahne:yoklama_ver', args=[prova.pk]), {'durum': 'evet'})
        assert Yoklama.objects.get(prova=prova, kullanici=oyuncu).durum == 'evet'
        oyuncu_c.post(reverse('sahne:yoklama_ver', args=[prova.pk]), {'durum': 'hayir', 'not_metni': 'Sınav'})
        y = Yoklama.objects.get(prova=prova, kullanici=oyuncu)
        assert (y.durum, y.not_metni) == ('hayir', 'Sınav')
        assert Yoklama.objects.filter(prova=prova).count() == 1

    def test_gecersiz_durum_reddedilir(self, oyuncu_c, prova):
        oyuncu_c.post(reverse('sahne:yoklama_ver', args=[prova.pk]), {'durum': 'kesin'})
        assert not Yoklama.objects.exists()

    def test_kadroda_olmayan_yanit_veremez(self, yonetmen, prova):
        # yönetmen prova kadrosunda değil
        istemci(yonetmen).post(reverse('sahne:yoklama_ver', args=[prova.pk]), {'durum': 'evet'})
        assert not Yoklama.objects.exists()

    def test_baskasinin_provasina_yanit_verilemez(self, oyuncu2, prova):
        yanit = istemci(oyuncu2).post(reverse('sahne:yoklama_ver', args=[prova.pk]), {'durum': 'evet'})
        assert yanit.status_code == 404
        assert not Yoklama.objects.exists()

    def test_baslamis_prova_icin_yanit_verilemez(self, oyuncu_c, gecmis_prova):
        oyuncu_c.post(reverse('sahne:yoklama_ver', args=[gecmis_prova.pk]), {'durum': 'evet'})
        assert not Yoklama.objects.exists()

    def test_yoklama_formunda_bos_secenek_yok(self, oyuncu_c, prova):
        """Regresyon: radyo düğmelerinde gereksiz '---------' seçeneği çıkmamalı."""
        yanit = oyuncu_c.get(reverse('sahne:prova_detay', args=[prova.pk]))
        secenekler = [str(s.data['value']) for s in yanit.context['yoklama_formu']['durum']]
        assert secenekler == ['evet', 'belki', 'hayir']
        assert '---------' not in yanit.content.decode()

    def test_yoklama_get_kabul_etmez(self, oyuncu_c, prova):
        assert oyuncu_c.get(reverse('sahne:yoklama_ver', args=[prova.pk])).status_code == 405

    def test_yonetmen_ozeti_gorur(self, yonetmen_c, oyuncu, oyuncu2, prova):
        prova.katilimcilar.add(oyuncu2)
        Yoklama.objects.create(prova=prova, kullanici=oyuncu, durum='evet')
        yanit = yonetmen_c.get(reverse('sahne:prova_detay', args=[prova.pk]))
        assert yanit.context['yoklama_ozeti'] == {'evet': 1, 'belki': 0, 'hayir': 0, 'bekleyen': 1}

    def test_oyuncu_yanit_formunu_gorur_yonetmen_gormez(self, oyuncu_c, yonetmen_c, prova):
        assert 'Katılacak mısın' in oyuncu_c.get(reverse('sahne:prova_detay', args=[prova.pk])).content.decode()
        assert 'Katılacak mısın' not in yonetmen_c.get(reverse('sahne:prova_detay', args=[prova.pk])).content.decode()

    def test_dashboard_bekleyen_yanit_sayisi(self, oyuncu_c, oyuncu, prova):
        assert oyuncu_c.get(reverse('sahne:dashboard')).context['bekleyen_yoklama_sayisi'] == 1
        Yoklama.objects.create(prova=prova, kullanici=oyuncu, durum='evet')
        assert oyuncu_c.get(reverse('sahne:dashboard')).context['bekleyen_yoklama_sayisi'] == 0


class TestTakvim:
    def test_bu_ay_gorunur(self, yonetmen_c, prova):
        yanit = yonetmen_c.get(reverse('sahne:prova_takvim'), {'yil': prova.tarih.year, 'ay': prova.tarih.month})
        assert prova.baslik in yanit.content.decode()

    @pytest.mark.parametrize('sorgu', [
        {'yil': '99999', 'ay': '1'}, {'yil': '0', 'ay': '1'}, {'yil': 'abc'},
        {'ay': '13'}, {'ay': '0'}, {'yil': '-5', 'ay': '5'}, {'yil': '2026', 'ay': 'x'},
    ])
    def test_gecersiz_parametreler_500_uretmez(self, yonetmen_c, sorgu):
        assert yonetmen_c.get(reverse('sahne:prova_takvim'), sorgu).status_code == 200

    def test_yil_sinirinda_gezinme_baglantisi_yok(self, yonetmen_c):
        yanit = yonetmen_c.get(reverse('sahne:prova_takvim'), {'yil': '2100', 'ay': '12'})
        assert yanit.context['sonraki'] is None

    def test_aralik_ocak_gecisi(self, yonetmen_c):
        yanit = yonetmen_c.get(reverse('sahne:prova_takvim'), {'yil': '2026', 'ay': '12'})
        assert yanit.context['sonraki'] == {'yil': 2027, 'ay': 1}
        yanit = yonetmen_c.get(reverse('sahne:prova_takvim'), {'yil': '2026', 'ay': '1'})
        assert yanit.context['onceki'] == {'yil': 2025, 'ay': 12}

    def test_oyuncu_yalnizca_kendi_provalarini_gorur(self, oyuncu2, prova):
        yanit = istemci(oyuncu2).get(reverse('sahne:prova_takvim'), {'yil': prova.tarih.year, 'ay': prova.tarih.month})
        assert prova.baslik not in yanit.content.decode()

    def test_gecmis_provalar_sayfalanir(self, yonetmen_c, topluluk):
        for i in range(20):
            Prova.objects.create(topluluk=topluluk, baslik=f'Eski {i:02d}', tarih=gun(-10 - i), saat=time(10, 0))
        ilk = yonetmen_c.get(reverse('sahne:prova_listesi'))
        assert len(ilk.context['gecmis_sayfa']) == 15
        ikinci = yonetmen_c.get(reverse('sahne:prova_listesi'), {'sayfa': 2})
        assert len(ikinci.context['gecmis_sayfa']) == 5


class TestIcal:
    def test_katilimci_kendi_provalarini_alir(self, oyuncu, prova, client):
        anahtar = oyuncu.profil.takvim_anahtarini_getir()
        yanit = client.get(reverse('sahne:takvim_ical', args=[anahtar]))
        assert yanit.status_code == 200
        assert yanit['Content-Type'].startswith('text/calendar')
        govde = yanit.content.decode()
        assert govde.startswith('BEGIN:VCALENDAR') and govde.rstrip().endswith('END:VCALENDAR')
        assert f'UID:prova-{prova.pk}@sahnearkasi' in govde
        assert 'SUMMARY:Sahne 1 çalışması' in govde
        assert 'LOCATION:Ana Sahne' in govde

    def test_katilimci_olmadigi_provayi_almaz(self, oyuncu2, prova, client):
        anahtar = oyuncu2.profil.takvim_anahtarini_getir()
        assert 'BEGIN:VEVENT' not in client.get(reverse('sahne:takvim_ical', args=[anahtar])).content.decode()

    def test_yonetmen_toplulugun_tum_provalarini_alir(self, yonetmen, prova, client):
        anahtar = yonetmen.profil.takvim_anahtarini_getir()
        assert f'prova-{prova.pk}@' in client.get(reverse('sahne:takvim_ical', args=[anahtar])).content.decode()

    def test_baska_toplulugun_provasi_sizmaz(self, oyuncu, prova, diger, client):
        anahtar = oyuncu.profil.takvim_anahtarini_getir()
        assert f"prova-{diger['prova'].pk}@" not in client.get(reverse('sahne:takvim_ical', args=[anahtar])).content.decode()

    def test_gecersiz_anahtar_404(self, client, db):
        assert client.get(reverse('sahne:takvim_ical', args=['yok-boyle-bir-anahtar'])).status_code == 404

    def test_yenilenen_anahtar_eskisini_gecersiz_kilar(self, oyuncu, prova, client):
        eski = oyuncu.profil.takvim_anahtarini_getir()
        oyuncu.profil.takvim_anahtarini_yenile()
        assert client.get(reverse('sahne:takvim_ical', args=[eski])).status_code == 404

    def test_pasif_kullanici_takvimi_alamaz(self, oyuncu, prova, client):
        anahtar = oyuncu.profil.takvim_anahtarini_getir()
        oyuncu.is_active = False
        oyuncu.save()
        assert client.get(reverse('sahne:takvim_ical', args=[anahtar])).status_code == 404
