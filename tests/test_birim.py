"""Saf birim testleri: diff, replik ayrıştırıcı, iCal, doğrulayıcılar, azaltıcılar."""
from datetime import time, timedelta
from types import SimpleNamespace

import pytest
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.utils import timezone

from sahne import throttle
from sahne.diff import satir_farki
from sahne.ical import _katla, takvim_uret
from sahne.models import Prova, davet_kodu_uret
from sahne.replikler import (
    ad_normallestir,
    bloklara_ayir,
    konusmaci_eslesiyor_mu,
    replikleri_isaretle,
    sahnelere_ayir,
    tr_buyuk,
)
from sahne.templatetags.sahne_extras import bas_harfler
from sahne.validators import senaryo_dosyasi_dogrula


class TestDiff:
    def test_ayni_metin_fark_uretmez(self):
        f = satir_farki('a\nb\nc', 'a\nb\nc')
        assert not f.degisti_mi and (f.eklenen, f.silinen) == (0, 0)

    def test_bos_iki_metin(self):
        assert satir_farki('', '').satirlar == []
        assert satir_farki(None, None).degisti_mi is False

    def test_yalnizca_ekleme(self):
        f = satir_farki('a', 'a\nb')
        assert (f.eklenen, f.silinen) == (1, 0)
        assert [s.tur for s in f.satirlar] == ['eq', 'add']

    def test_yalnizca_silme(self):
        f = satir_farki('a\nb', 'a')
        assert (f.eklenen, f.silinen) == (0, 1)

    def test_kelime_duzeyinde_vurgu(self):
        f = satir_farki('Merhaba güzel dünya', 'Merhaba kötü dünya')
        silinen = next(s for s in f.satirlar if s.tur == 'del')
        eklenen = next(s for s in f.satirlar if s.tur == 'add')
        assert '<mark>güzel</mark>' in str(silinen.html)
        assert '<mark>kötü</mark>' in str(eklenen.html)
        assert 'Merhaba' in str(silinen.html) and '<mark>Merhaba' not in str(silinen.html)

    def test_uzun_ortak_bolumler_katlanir(self):
        satirlar = [f'satır {i}' for i in range(40)]
        eski = '\n'.join(satirlar)
        yeni = '\n'.join([*satirlar[:20], 'DEĞİŞTİ', *satirlar[21:]])
        f = satir_farki(eski, yeni)
        assert any(s.tur == 'gap' for s in f.satirlar)
        assert len(f.satirlar) < 15                       # 40 satırın tamamı gösterilmez
        assert (f.eklenen, f.silinen) == (1, 1)

    def test_cok_uzun_ayni_metinler_aynidir_der(self, monkeypatch):
        monkeypatch.setattr('sahne.diff.MAKS_SATIR', 3)
        f = satir_farki('a\nb\nc\nd', 'a\nb\nc\nd')
        assert [s.html for s in f.satirlar] == ['Metinler aynı.']
        assert (f.eklenen, f.silinen, f.degisti_mi) == (0, 0, False)

    def test_satir_numaralari(self):
        f = satir_farki('a\nb', 'a\nX\nb')
        ekleme = next(s for s in f.satirlar if s.tur == 'add')
        assert ekleme.eski_no is None and ekleme.yeni_no == 2

    def test_html_kacisi(self):
        f = satir_farki('<b>eski</b>', '<i>yeni</i> & "tırnak"')
        for s in f.satirlar:
            assert '<b>' not in str(s.html) and '<i>' not in str(s.html)

    def test_buyuk_metin_hizli(self):
        eski = '\n'.join(f'satır {i} ' + 'kelime ' * 8 for i in range(3000))
        yeni = eski.replace('satır 1500', 'SATIR 1500')
        baslangic = timezone.now()
        f = satir_farki(eski, yeni)
        assert (timezone.now() - baslangic) < timedelta(seconds=3)
        assert (f.eklenen, f.silinen) == (1, 1)


class TestReplikler:
    def test_tr_buyuk(self):
        assert tr_buyuk('istanbul') == 'İSTANBUL'
        assert tr_buyuk('ışık') == 'IŞIK'

    def test_ad_normallestirme(self):
        assert ad_normallestir('Bottom (Dokumacı)') == 'BOTTOM'
        assert ad_normallestir('  lyubov   ranevskaya ') == 'LYUBOV RANEVSKAYA'

    @pytest.mark.parametrize('konusmaci, karakter, beklenen', [
        ('NURAY', 'Nuray', True),
        ('LYUBOV', 'Lyubov Ranevskaya', True),
        ('PRENS HAMLET', 'Hamlet', True),
        ('BOTTOM', 'Bottom (Dokumacı)', True),
        ('RÜZGÂR', 'Rüzgâr', True),
        ('FERİT', 'Nuray', False),
        ('', 'Nuray', False),
        ('ANNE', '', False),
    ])
    def test_eslesme(self, konusmaci, karakter, beklenen):
        assert konusmaci_eslesiyor_mu(konusmaci, karakter) is beklenen

    def test_bloklara_ayirma(self):
        metin = "1. PERDE — 1. SAHNE\nBir oda.\n\nAYŞE (fısıltıyla)\nMerhaba.\nNasılsın?\n\n(Kapı çalınır.)\n\nMEHMET:\nİyiyim."
        bloklar = bloklara_ayir(metin)
        assert [b.tur for b in bloklar] == ['anlatim', 'konusma', 'anlatim', 'konusma']
        assert bloklar[1].konusmaci == 'AYŞE' and bloklar[1].yonerge == 'fısıltıyla'
        assert bloklar[1].satirlar == ['Merhaba.', 'Nasılsın?']
        assert bloklar[3].konusmaci == 'MEHMET'

    def test_tek_satirlik_buyuk_harf_baslik_konusmaci_sayilmaz(self):
        bloklar = bloklara_ayir('SAHNE ÖNCESİ\n\nAYŞE\nMerhaba.')
        assert bloklar[0].tur == 'anlatim'

    def test_kucuk_harfle_baslayan_satir_konusmaci_degildir(self):
        assert bloklara_ayir('Nuray\nMerhaba.')[0].tur == 'anlatim'

    def test_replik_isaretleme_ve_tetik(self):
        metin = 'AYŞE\nBir.\nİki.\n\nMEHMET\nÜç.\n\nAYŞE\nDört.'
        bloklar = replikleri_isaretle(metin, ['Ayşe'])
        assert [b.benim for b in bloklar] == [True, False, True]
        assert bloklar[0].tetik == ''            # ilk konuşmanın tetiği yok
        assert bloklar[2].tetik == 'Üç.'

    def test_bos_metin(self):
        assert bloklara_ayir('') == [] and bloklara_ayir(None) == []

    def test_kapak_sayfasi_konusmaci_sayilmaz(self):
        metin = 'SON PERDE ÖNCESİ\nTek perdelik komedi\n(Demo metni.)\n\n1. PERDE — 1. SAHNE\nBir kulis.\n\nNURAY\nMerhaba.\n\nKEMAL\nSelam.'
        bloklar = replikleri_isaretle(metin, ['Kemal'])
        assert bloklar[0].tur == 'anlatim'
        assert [b.konusmaci for b in bloklar if b.tur == 'konusma'] == ['NURAY', 'KEMAL']
        assert bloklar[-1].tetik == 'Merhaba.'        # tetik, kapak sayfasından değil NURAY'dan gelir

    def test_basliksiz_metnin_ilk_konusmasi_korunur(self):
        bloklar = bloklara_ayir('AYŞE\nMerhaba.\n\nMEHMET\nSelam.')
        assert bloklar[0].tur == 'konusma' and bloklar[0].konusmaci == 'AYŞE'

    def test_ilk_konusma_sahne_basligindan_once_ise_bile_kapak_degilse_korunur(self):
        # Başlık yok; ilk blok gerçek bir konuşma
        bloklar = replikleri_isaretle('NURAY\nİlk söz.\n\nKEMAL\nİkinci.', ['Nuray'])
        assert bloklar[0].benim


class TestSahneler:
    def test_sahnelere_ayirma(self):
        metin = (
            'OYUN\nKapak sayfası\n\n1. PERDE — 1. SAHNE\nBir kulis.\n\nNURAY\nA.\n\nFERİT\nB.\n\nNURAY\nC.'
            '\n\n1. PERDE — 2. SAHNE\nAynı yer.\n\nKEMAL\nD.'
        )
        assert sahnelere_ayir(metin) == [
            ('1. PERDE — 1. SAHNE', ['NURAY', 'FERİT']),     # sırayla, tekrarsız; kapak konuşmacı değil
            ('1. PERDE — 2. SAHNE', ['KEMAL']),
        ]

    def test_perde_altindaki_sahne_perdeyle_adlandirilir(self):
        metin = (
            'BİRİNCİ PERDE\n\n1. SAHNE\nOda.\n\nAYŞE\nA.\n\n2. SAHNE\nBahçe.\n\nMEHMET\nB.'
            '\n\nİKİNCİ PERDE\n\n1. SAHNE\nYol.\n\nAYŞE\nC.'
        )
        assert [b for b, _ in sahnelere_ayir(metin)] == [
            'BİRİNCİ PERDE — 1. SAHNE', 'BİRİNCİ PERDE — 2. SAHNE', 'İKİNCİ PERDE — 1. SAHNE',
        ]

    def test_birlesik_basliktan_sonraki_sahne_ayni_perdede(self):
        metin = '1. PERDE — 1. SAHNE\nOda.\n\nAYŞE\nA.\n\n2. SAHNE\nBahçe.\n\nMEHMET\nB.'
        assert [b for b, _ in sahnelere_ayir(metin)] == ['1. PERDE — 1. SAHNE', '1. PERDE — 2. SAHNE']

    def test_yalnizca_perde_basligi_bir_sahnedir(self):
        assert sahnelere_ayir('PERDE 1\n\nAYŞE\nA.') == [('PERDE 1', ['AYŞE'])]

    def test_basliktan_onceki_konusma_atlanir(self):
        metin = 'AYŞE\nÖnsöz.\n\nMEHMET\nSelam.\n\n1. SAHNE\nOda.\n\nKEMAL\nA.'
        assert sahnelere_ayir(metin) == [('1. SAHNE', ['KEMAL'])]

    def test_basliksiz_ve_bos_metin_sahnesizdir(self):
        assert sahnelere_ayir('AYŞE\nMerhaba.\n\nMEHMET\nSelam.') == []
        assert sahnelere_ayir('') == [] and sahnelere_ayir(None) == []


class TestIcal:
    def test_uzun_satir_katlanir(self):
        satir = 'SUMMARY:' + 'ş' * 100
        katli = _katla(satir).split('\r\n')
        assert len(katli) > 1
        assert all(len(p.encode('utf-8')) <= 75 for p in katli)
        assert all(p.startswith(' ') for p in katli[1:])
        assert ''.join([katli[0]] + [p[1:] for p in katli[1:]]) == satir

    def test_kisa_satir_katlanmaz(self):
        assert _katla('SUMMARY:kısa') == 'SUMMARY:kısa'

    def test_ozel_karakterler_kacirilir(self, topluluk):
        p = Prova.objects.create(
            topluluk=topluluk, baslik='A; B, C\\D', aciklama='satır1\nsatır2',
            tarih=timezone.localdate(), saat=time(10, 0),
        )
        cikti = takvim_uret([p], 'Takvim', 'http://x')
        assert 'SUMMARY:A\\; B\\, C\\\\D' in cikti
        assert 'satır1\\nsatır2' in cikti
        assert '\r\n' in cikti and cikti.endswith('\r\n')

    def test_saatler_utc_olarak_yazilir(self, topluluk):
        p = Prova.objects.create(
            topluluk=topluluk, baslik='Saat', tarih=timezone.localdate(),
            saat=time(19, 0), bitis_saati=time(21, 0),
        )
        cikti = takvim_uret([p], 'T', 'http://x')
        assert 'DTSTART:' in cikti and 'DTEND:' in cikti
        baslangic = next(s for s in cikti.split('\r\n') if s.startswith('DTSTART:'))
        assert baslangic.endswith('Z')
        assert baslangic[-7:-5] == '16'      # 19:00 İstanbul (UTC+3) → 16:00 UTC

    def test_bos_takvim_gecerli(self):
        cikti = takvim_uret([], 'Boş', 'http://x')
        assert cikti.startswith('BEGIN:VCALENDAR') and 'BEGIN:VEVENT' not in cikti


class TestDogrulayici:
    def test_yuklenmis_dosya_yeniden_dogrulanmaz(self):
        class Kayitli:
            _committed = True
        senaryo_dosyasi_dogrula(Kayitli())   # istisna atmamalı

    def test_buyuk_kucuk_harf_uzanti(self):
        senaryo_dosyasi_dogrula(SimpleUploadedFile('OYUN.PDF', b'%PDF-1.7 icerik'))

    def test_bozuk_dosya(self):
        with pytest.raises(ValidationError):
            senaryo_dosyasi_dogrula(SimpleUploadedFile('a.pdf', b'PK\x03\x04'))

    def test_dosya_imlec_basa_sarilir(self):
        d = SimpleUploadedFile('a.txt', b'merhaba')
        senaryo_dosyasi_dogrula(d)
        assert d.read() == b'merhaba'


class TestDavetKodu:
    def test_bicim_ve_benzersizlik(self):
        kodlar = {davet_kodu_uret() for _ in range(200)}
        assert len(kodlar) == 200
        assert all(len(k) == 8 and k.isalnum() and k == k.upper() for k in kodlar)
        assert all(not (set(k) & set('01OIL')) for k in kodlar)   # karışan karakterler yok


class TestThrottle:
    def test_sayac_ve_sifirlama(self, settings):
        settings.SA_GIRIS_MAKS_DENEME = 3
        for _ in range(2):
            throttle.hata_kaydet('t', '1.1.1.1', 'Ali')
        assert not throttle.kilitli_mi('t', '1.1.1.1', 'ali')
        throttle.hata_kaydet('t', '1.1.1.1', 'ALI')      # anahtar büyük/küçük harf duyarsız
        assert throttle.kilitli_mi('t', '1.1.1.1', 'ali')
        throttle.sifirla('t', '1.1.1.1', 'ali')
        assert not throttle.kilitli_mi('t', '1.1.1.1', 'ali')

    def test_anahtarlar_yalitilir(self, settings):
        settings.SA_GIRIS_MAKS_DENEME = 1
        throttle.hata_kaydet('t', 'a')
        assert throttle.kilitli_mi('t', 'a') and not throttle.kilitli_mi('t', 'b')
        assert not throttle.kilitli_mi('baska', 'a')

    def test_anahtarin_suresi_tam_dolarsa_sayac_birden_baslar(self, monkeypatch):
        def suresi_doldu(anahtar):
            raise ValueError(anahtar)
        monkeypatch.setattr(throttle.cache, 'incr', suresi_doldu)
        assert throttle.hata_kaydet('t', 'a') == 1
        monkeypatch.undo()
        assert throttle.hata_kaydet('t', 'a') == 2

    def test_istemci_ip_proxy_arkasinda(self, settings, rf):
        # İstemci "1.2.3.4" yazdı; güvenilir vekil gerçek istemciyi (9.9.9.9) sağa ekledi
        istek = rf.get('/', HTTP_X_FORWARDED_FOR='1.2.3.4, 9.9.9.9', REMOTE_ADDR='10.0.0.1')
        settings.SA_PROXY_ARKASINDA = False
        assert throttle.istemci_ip(istek) == '10.0.0.1'      # vekil yokken başlığa güvenilmez
        settings.SA_PROXY_ARKASINDA = True
        settings.SA_VEKIL_SAYISI = 1
        assert throttle.istemci_ip(istek) == '9.9.9.9'       # sahte sol değer değil, vekilin eklediği

    def test_istemci_ip_birden_cok_vekil(self, settings, rf):
        # istemci → CDN → yük dengeleyici → uygulama: başlık "<sahte>, <istemci>, <CDN>"
        istek = rf.get('/', HTTP_X_FORWARDED_FOR='6.6.6.6, 9.9.9.9, 172.16.0.5', REMOTE_ADDR='10.0.0.1')
        settings.SA_PROXY_ARKASINDA = True
        settings.SA_VEKIL_SAYISI = 2
        assert throttle.istemci_ip(istek) == '9.9.9.9'

    def test_istemci_ip_baslik_beklenenden_kisaysa_dogrudan_adres(self, settings, rf):
        """Vekilsiz (ör. sağlık denetimi) gelen istek: başlık yoksa/kısaysa gerçek adres."""
        settings.SA_PROXY_ARKASINDA = True
        settings.SA_VEKIL_SAYISI = 2
        assert throttle.istemci_ip(rf.get('/', REMOTE_ADDR='10.0.0.1')) == '10.0.0.1'
        assert throttle.istemci_ip(
            rf.get('/', HTTP_X_FORWARDED_FOR='6.6.6.6', REMOTE_ADDR='10.0.0.1')
        ) == '10.0.0.1'


class TestBasHarfler:
    def test_kullanici_yoksa_soru_isareti(self):
        assert bas_harfler(None) == '?'

    def test_adi_bos_kullanici_soru_isareti(self):
        kullanici = SimpleNamespace(profil=None, get_full_name=lambda: '', username='   ')
        assert bas_harfler(kullanici) == '?'

    def test_tek_ve_cok_parcali_ad(self):
        assert bas_harfler(SimpleNamespace(profil=None, get_full_name=lambda: '', username='deniz')) == 'DE'
        assert bas_harfler(SimpleNamespace(profil=None, get_full_name=lambda: 'Ayşe Nur Kaya', username='x')) == 'AK'


class TestBootstrapMixin:
    def test_coklu_secim_form_select_ve_boy_alir(self):
        from django import forms

        from sahne.forms import BootstrapFormMixin

        class Form(BootstrapFormMixin, forms.Form):
            secim = forms.MultipleChoiceField(choices=[('a', 'A')])

            def __init__(self, *args, **kwargs):
                super().__init__(*args, **kwargs)
                self._bootstrap_uygula()

        attrs = Form().fields['secim'].widget.attrs
        assert (attrs['class'], attrs['size']) == ('form-select', '6')
