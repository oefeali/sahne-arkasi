"""Karakter ağacı ve notlar, duyurular, görev panosu."""
from datetime import timedelta

from django.urls import reverse
from django.utils import timezone

from sahne.models import Duyuru, Gorev, Karakter, KarakterNotu
from tests.conftest import istemci


def not_ekle(client, karakter, **ek):
    veri = {'baslik': 'Not', 'icerik': 'İçerik', 'paylasimli': 'on'}
    veri.update(ek)
    return client.post(reverse('sahne:not_ekle', args=[karakter.pk]), veri)


class TestKarakter:
    def test_yonetmen_karakter_ekler(self, yonetmen_c, senaryo, oyuncu):
        yanit = yonetmen_c.post(reverse('sahne:karakter_olustur'), {
            'ad': 'Ferit', 'senaryo': senaryo.pk, 'grup': 'Teknik', 'oyuncu': oyuncu.pk, 'aciklama': '',
        })
        assert yanit.status_code == 302
        assert Karakter.objects.get(ad='Ferit').oyuncu == oyuncu

    def test_karaktere_yalnizca_oyuncu_atanabilir(self, yonetmen_c, senaryo, yonetmen, teknik):
        for kisi in (yonetmen, teknik):
            yanit = yonetmen_c.post(reverse('sahne:karakter_olustur'), {
                'ad': 'X', 'senaryo': senaryo.pk, 'oyuncu': kisi.pk,
            })
            assert yanit.status_code == 200
        assert not Karakter.objects.filter(ad='X').exists()

    def test_ayni_senaryoda_ayni_ad_reddedilir_buyuk_kucuk_duyarsiz(self, yonetmen_c, senaryo, karakter):
        yanit = yonetmen_c.post(reverse('sahne:karakter_olustur'), {'ad': 'NURAY', 'senaryo': senaryo.pk})
        assert yanit.status_code == 200
        assert 'zaten var' in yanit.content.decode()

    def test_duzenle_ve_sil(self, yonetmen_c, karakter):
        yonetmen_c.post(reverse('sahne:karakter_duzenle', args=[karakter.pk]), {
            'ad': 'Nuray Hanım', 'senaryo': karakter.senaryo.pk, 'grup': 'Yeni Küme',
        })
        karakter.refresh_from_db()
        assert karakter.ad == 'Nuray Hanım' and karakter.oyuncu is None
        yonetmen_c.post(reverse('sahne:karakter_sil', args=[karakter.pk]))
        assert not Karakter.objects.filter(pk=karakter.pk).exists()

    def test_oyuncu_karakteri_duzenleyemez_silemez(self, oyuncu_c, karakter):
        oyuncu_c.post(reverse('sahne:karakter_duzenle', args=[karakter.pk]), {'ad': 'Hile', 'senaryo': karakter.senaryo.pk})
        oyuncu_c.post(reverse('sahne:karakter_sil', args=[karakter.pk]))
        karakter.refresh_from_db()
        assert karakter.ad == 'Nuray'

    def test_agac_kumelere_gore_gruplanir_diger_sona(self, yonetmen_c, senaryo, karakter):
        Karakter.objects.create(senaryo=senaryo, ad='Kemal', grup='')
        Karakter.objects.create(senaryo=senaryo, ad='Ferit', grup='Teknik')
        agac = yonetmen_c.get(reverse('sahne:karakter_agaci')).context['agac']
        assert [d['ad'] for d in agac[0]['dallar']] == ['Teknik', 'Yönetim', 'Diğer']
        assert agac[0]['karakter_sayisi'] == 3


class TestNotlar:
    def test_not_ekleme_yalnizca_post(self, oyuncu_c, karakter):
        assert oyuncu_c.get(reverse('sahne:not_ekle', args=[karakter.pk])).status_code == 405

    def test_bos_not_reddedilir(self, oyuncu_c, karakter):
        not_ekle(oyuncu_c, karakter, icerik='')
        assert KarakterNotu.objects.count() == 0

    def test_ozel_not_baskalarina_gorunmez(self, oyuncu_c, oyuncu2, karakter):
        not_ekle(oyuncu_c, karakter, icerik='GİZLİ NOT', paylasimli='')
        govde = istemci(oyuncu2).get(reverse('sahne:karakter_detay', args=[karakter.pk])).content.decode()
        assert 'GİZLİ NOT' not in govde
        assert 'GİZLİ NOT' in oyuncu_c.get(reverse('sahne:karakter_detay', args=[karakter.pk])).content.decode()

    def test_ozel_not_yonetmene_de_gorunmez(self, oyuncu_c, yonetmen_c, karakter):
        not_ekle(oyuncu_c, karakter, icerik='GİZLİ NOT', paylasimli='')
        assert 'GİZLİ NOT' not in yonetmen_c.get(reverse('sahne:karakter_detay', args=[karakter.pk])).content.decode()

    def test_paylasimli_not_herkese_gorunur(self, oyuncu_c, oyuncu2, karakter):
        not_ekle(oyuncu_c, karakter, icerik='HERKESE AÇIK')
        assert 'HERKESE AÇIK' in istemci(oyuncu2).get(reverse('sahne:karakter_detay', args=[karakter.pk])).content.decode()

    def test_agactaki_sayac_baskasinin_ozel_notunu_saymaz(self, oyuncu_c, oyuncu2, karakter):
        not_ekle(oyuncu_c, karakter, paylasimli='')       # özel
        not_ekle(oyuncu_c, karakter, paylasimli='on')     # paylaşımlı

        def sayac(c):
            agac = c.get(reverse('sahne:karakter_agaci')).context['agac']
            return agac[0]['dallar'][0]['karakterler'][0].gorunen_not_sayisi

        assert sayac(oyuncu_c) == 2
        assert sayac(istemci(oyuncu2)) == 1

    def test_yalnizca_yazar_duzenleyebilir(self, oyuncu_c, oyuncu2, karakter):
        not_ekle(oyuncu_c, karakter, icerik='ilk')
        n = KarakterNotu.objects.get()
        istemci(oyuncu2).post(reverse('sahne:not_duzenle', args=[n.pk]), {'icerik': 'ele geçirildi', 'paylasimli': 'on'})
        n.refresh_from_db()
        assert n.icerik == 'ilk'
        oyuncu_c.post(reverse('sahne:not_duzenle', args=[n.pk]), {'icerik': 'güncel', 'paylasimli': 'on'})
        n.refresh_from_db()
        assert n.icerik == 'güncel' and n.guncelleme_tarihi is not None

    def test_yazar_siler(self, oyuncu_c, karakter):
        not_ekle(oyuncu_c, karakter)
        n = KarakterNotu.objects.get()
        assert oyuncu_c.get(reverse('sahne:not_sil', args=[n.pk])).status_code == 200
        oyuncu_c.post(reverse('sahne:not_sil', args=[n.pk]))
        assert not KarakterNotu.objects.exists()

    def test_baskasi_silemez(self, oyuncu_c, oyuncu2, karakter):
        not_ekle(oyuncu_c, karakter)
        n = KarakterNotu.objects.get()
        istemci(oyuncu2).post(reverse('sahne:not_sil', args=[n.pk]))
        assert KarakterNotu.objects.exists()

    def test_yonetmen_paylasimli_notu_silebilir_ozeli_silemez(self, oyuncu_c, yonetmen_c, karakter):
        not_ekle(oyuncu_c, karakter, icerik='paylaşımlı')
        not_ekle(oyuncu_c, karakter, icerik='özel', paylasimli='')
        paylasimli = KarakterNotu.objects.get(icerik='paylaşımlı')
        ozel = KarakterNotu.objects.get(icerik='özel')
        yonetmen_c.post(reverse('sahne:not_sil', args=[ozel.pk]))
        assert KarakterNotu.objects.filter(pk=ozel.pk).exists()
        yonetmen_c.post(reverse('sahne:not_sil', args=[paylasimli.pk]))
        assert not KarakterNotu.objects.filter(pk=paylasimli.pk).exists()

    def test_not_icinde_html_kacisi(self, oyuncu_c, karakter):
        not_ekle(oyuncu_c, karakter, icerik='<script>alert(1)</script>')
        assert '<script>alert(1)' not in oyuncu_c.get(reverse('sahne:karakter_detay', args=[karakter.pk])).content.decode()


class TestDuyuru:
    def test_yonetmen_duyuru_yapar_duzenler_siler(self, yonetmen_c, topluluk):
        yonetmen_c.post(reverse('sahne:duyuru_olustur'), {'baslik': 'Merhaba', 'icerik': 'Dünya'})
        d = Duyuru.objects.get(baslik='Merhaba')
        assert d.topluluk == topluluk
        yonetmen_c.post(reverse('sahne:duyuru_duzenle', args=[d.pk]), {'baslik': 'Selam', 'icerik': 'Dünya'})
        d.refresh_from_db()
        assert d.baslik == 'Selam'
        yonetmen_c.post(reverse('sahne:duyuru_sil', args=[d.pk]))
        assert not Duyuru.objects.exists()

    def test_oyuncu_duyuru_yonetemez(self, oyuncu_c, duyuru):
        oyuncu_c.post(reverse('sahne:duyuru_olustur'), {'baslik': 'Hile', 'icerik': 'x'})
        oyuncu_c.post(reverse('sahne:duyuru_sil', args=[duyuru.pk]))
        assert Duyuru.objects.count() == 1

    def test_liste_herkese_acik_ve_sayfalanir(self, oyuncu_c, topluluk, yonetmen):
        for i in range(12):
            Duyuru.objects.create(topluluk=topluluk, baslik=f'D{i}', icerik='x', yayinlayan=yonetmen)
        assert len(oyuncu_c.get(reverse('sahne:duyuru_listesi')).context['sayfa']) == 10


class TestGorev:
    def test_yonetmen_gorev_olusturur(self, yonetmen_c, teknik, topluluk):
        yanit = yonetmen_c.post(reverse('sahne:gorev_olustur'), {
            'baslik': 'Işık kur', 'kategori': 'isik', 'atanan': teknik.pk, 'durum': 'yapilacak',
        })
        assert yanit.status_code == 302
        assert Gorev.objects.get(baslik='Işık kur').topluluk == topluluk

    def test_sorumlu_kendi_gorevinin_durumunu_degistirir(self, gorev, teknik):
        istemci(teknik).post(reverse('sahne:gorev_durum', args=[gorev.pk]), {'durum': 'devam'})
        gorev.refresh_from_db()
        assert gorev.durum == 'devam'

    def test_baskasinin_gorevini_degistiremez(self, gorev, oyuncu_c):
        oyuncu_c.post(reverse('sahne:gorev_durum', args=[gorev.pk]), {'durum': 'tamam'})
        gorev.refresh_from_db()
        assert gorev.durum == 'yapilacak'

    def test_yonetmen_herhangi_gorevi_degistirir(self, gorev, yonetmen_c):
        yonetmen_c.post(reverse('sahne:gorev_durum', args=[gorev.pk]), {'durum': 'tamam'})
        gorev.refresh_from_db()
        assert gorev.durum == 'tamam'

    def test_gecersiz_durum_reddedilir(self, gorev, yonetmen_c):
        yonetmen_c.post(reverse('sahne:gorev_durum', args=[gorev.pk]), {'durum': 'iptal'})
        gorev.refresh_from_db()
        assert gorev.durum == 'yapilacak'

    def test_durum_degisikliginden_sonra_dis_siteye_yonlenmez(self, gorev, yonetmen_c):
        yanit = yonetmen_c.post(
            reverse('sahne:gorev_durum', args=[gorev.pk]),
            {'durum': 'devam', 'next': 'https://kotu.example/'},
        )
        assert 'kotu.example' not in yanit['Location']

    def test_gecikme_hesabi(self, gorev):
        assert not gorev.gecikti_mi
        gorev.son_tarih = timezone.localdate() - timedelta(days=1)
        assert gorev.gecikti_mi
        gorev.durum = 'tamam'
        assert not gorev.gecikti_mi

    def test_pano_kolonlara_ve_filtrelere_gore_gruplar(self, yonetmen_c, gorev, topluluk):
        Gorev.objects.create(topluluk=topluluk, baslik='Ses kaydı', kategori='ses', durum='tamam')
        ctx = yonetmen_c.get(reverse('sahne:gorev_panosu')).context
        assert [len(k['gorevler']) for k in ctx['kolonlar']] == [1, 0, 1]
        ctx = yonetmen_c.get(reverse('sahne:gorev_panosu'), {'kategori': 'ses'}).context
        assert ctx['toplam'] == 1
        ctx = yonetmen_c.get(reverse('sahne:gorev_panosu'), {'kategori': 'gecersiz'}).context
        assert ctx['toplam'] == 2 and ctx['kategori'] == ''

    def test_yalnizca_benimkiler_filtresi(self, gorev, teknik, yonetmen_c):
        assert yonetmen_c.get(reverse('sahne:gorev_panosu'), {'benim': '1'}).context['toplam'] == 0
        assert istemci(teknik).get(reverse('sahne:gorev_panosu'), {'benim': '1'}).context['toplam'] == 1

    def test_yonetmen_gorevi_duzenler(self, yonetmen_c, gorev, teknik):
        yanit = yonetmen_c.post(reverse('sahne:gorev_duzenle', args=[gorev.pk]), {
            'baslik': 'Perde ipini değiştir', 'kategori': 'dekor', 'atanan': teknik.pk, 'durum': 'devam',
        })
        assert yanit.status_code == 302
        gorev.refresh_from_db()
        assert (gorev.baslik, gorev.durum) == ('Perde ipini değiştir', 'devam')

    def test_yonetmen_gorevi_onaylayip_siler(self, yonetmen_c, gorev):
        onay = yonetmen_c.get(reverse('sahne:gorev_sil', args=[gorev.pk]))
        assert 'Perde ipi' in onay.content.decode() and Gorev.objects.exists()
        yanit = yonetmen_c.post(reverse('sahne:gorev_sil', args=[gorev.pk]))
        assert yanit.status_code == 302 and not Gorev.objects.exists()

    def test_oyuncu_gorevi_duzenleyemez(self, oyuncu_c, gorev):
        oyuncu_c.post(reverse('sahne:gorev_duzenle', args=[gorev.pk]), {
            'baslik': 'Hile', 'kategori': 'diger', 'durum': 'tamam',
        })
        gorev.refresh_from_db()
        assert gorev.baslik == 'Perde ipi'

    def test_oyuncu_gorev_olusturamaz_silemez(self, oyuncu_c, gorev):
        oyuncu_c.post(reverse('sahne:gorev_olustur'), {'baslik': 'Hile', 'kategori': 'diger', 'durum': 'yapilacak'})
        oyuncu_c.post(reverse('sahne:gorev_sil', args=[gorev.pk]))
        assert Gorev.objects.count() == 1
