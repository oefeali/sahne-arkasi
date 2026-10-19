"""`demo_veri` komutu: güvenlik korumaları, yeniden çalıştırılabilirlik, içerik bütünlüğü."""
import re

import pytest
from django.contrib.auth.models import User
from django.core.management import call_command
from django.core.management.base import CommandError

from sahne import demo_icerik as veri
from sahne.forms import ProvaFormu
from sahne.models import (
    Duyuru,
    Gorev,
    Karakter,
    KarakterNotu,
    Mesaj,
    Prova,
    Senaryo,
    Topluluk,
    Uyelik,
    Yoklama,
)
from sahne.replikler import replikleri_isaretle, sahnelere_ayir


class TestKorumalar:
    def test_debug_kapaliyken_reddedilir(self, db, settings):
        settings.DEBUG = False
        with pytest.raises(CommandError, match='DEBUG'):
            call_command('demo_veri')
        assert not User.objects.exists()

    def test_zorla_ile_calisir(self, db, settings):
        settings.DEBUG = False
        call_command('demo_veri', '--zorla', '--parola', 'x-demo-parola-1')
        assert User.objects.filter(username='deniz').exists()

    def test_varsayilan_parola_rastgele_ve_yazdirilir(self, db, settings, capsys):
        settings.DEBUG = True
        call_command('demo_veri')
        cikti = capsys.readouterr().out
        parola = re.search(r'parolası: (\S+)', cikti).group(1)
        assert len(parola) >= 10
        assert User.objects.get(username='deniz').check_password(parola)
        assert parola not in ('sahne1234', 'password')

    def test_parola_ortam_degiskeninden_okunur(self, db, settings, monkeypatch):
        settings.DEBUG = True
        monkeypatch.setenv('DEMO_PAROLA', 'ortamdan-gelen-1')
        # argparse varsayılanı içe aktarma anında okunur; açıkça verilenle aynı yolu izler
        call_command('demo_veri', '--parola', 'ortamdan-gelen-1')
        assert User.objects.get(username='aylin').check_password('ortamdan-gelen-1')

    def test_yonetici_bayragi_olmadan_kimse_superuser_degil(self, db, settings):
        settings.DEBUG = True
        call_command('demo_veri', '--parola', 'abcdefghij1')
        assert not User.objects.filter(is_superuser=True).exists()
        assert not User.objects.filter(is_staff=True).exists()

    def test_yonetici_bayragi_yalnizca_deniz(self, db, settings):
        settings.DEBUG = True
        call_command('demo_veri', '--parola', 'abcdefghij1', '--yonetici')
        assert list(User.objects.filter(is_superuser=True).values_list('username', flat=True)) == ['deniz']


@pytest.fixture
def demo(db, settings):
    settings.DEBUG = True
    call_command('demo_veri', '--parola', 'abcdefghij1')


class TestIcerik:
    def test_beklenen_sayilar(self, demo):
        assert Topluluk.objects.count() == 1
        assert User.objects.count() == len(veri.YONETMENLER) + len(veri.TEKNIK_EKIP) + len(veri.OYUNCULAR) + 1  # +ziyaretçi
        assert Senaryo.objects.count() == 3
        assert Karakter.objects.count() == sum(len(s['karakterler']) for s in veri.SENARYOLAR)
        assert Prova.objects.count() == 7 and Duyuru.objects.count() == 3
        assert Gorev.objects.count() == len(veri.GOREVLER) and KarakterNotu.objects.count() == len(veri.KARAKTER_NOTLARI)
        assert Yoklama.objects.exists()
        assert Mesaj.objects.count() == len(veri.SOHBET) >= 4

    def test_ziyaretci_hesabi_parolasiz_ve_yetkisiz(self, demo):
        z = User.objects.get(username='ziyaretci')
        assert not z.has_usable_password()
        assert not z.is_staff and not z.is_superuser
        assert z.uyelikler.get().rol == 'yonetmen'

    def test_roller(self, demo):
        roller = dict(Uyelik.objects.values_list('kullanici__username', 'rol'))
        assert roller['deniz'] == roller['selim'] == 'yonetmen'
        assert roller['tuna'] == roller['ilayda'] == 'teknik'
        assert roller['aylin'] == 'oyuncu'

    def test_yeniden_calistirma_kopya_uretmez(self, demo):
        sayilar = (User.objects.count(), Senaryo.objects.count(), Karakter.objects.count(),
                   Prova.objects.count(), Duyuru.objects.count(), Gorev.objects.count(),
                   KarakterNotu.objects.count(), Uyelik.objects.count(), Yoklama.objects.count(),
                   Mesaj.objects.count())
        call_command('demo_veri', '--parola', 'baskaparola11')
        assert sayilar == (User.objects.count(), Senaryo.objects.count(), Karakter.objects.count(),
                           Prova.objects.count(), Duyuru.objects.count(), Gorev.objects.count(),
                           KarakterNotu.objects.count(), Uyelik.objects.count(), Yoklama.objects.count(),
                           Mesaj.objects.count())
        assert User.objects.get(username='deniz').check_password('baskaparola11')   # parola güncellendi

    def test_surum_gecmisi_diff_icin_hazir(self, demo):
        s = Senaryo.objects.get(baslik='Son Perde Öncesi')
        assert s.surumler.count() == 2
        assert s.surumler.filter(versiyon='1.0').exists() and s.versiyon == '1.1'

    def test_tum_prova_katilimcilari_topluluk_uyesidir(self, demo):
        uyeler = set(Uyelik.objects.values_list('kullanici_id', flat=True))
        for p in Prova.objects.all():
            assert set(p.katilimcilar.values_list('pk', flat=True)) <= uyeler

    def test_atanan_oyuncular_gercekten_oyuncu(self, demo):
        for k in Karakter.objects.exclude(oyuncu=None):
            assert k.oyuncu.uyelikler.get().rol == 'oyuncu'

    def test_gecmis_ve_gelecek_provalar_var(self, demo):
        gelecek = [p for p in Prova.objects.all() if not p.gecti_mi]
        assert len(gelecek) >= 5 and any(p.gecti_mi for p in Prova.objects.all())

    def test_oyuncularin_replikleri_metinde_bulunur(self, demo):
        """Her atanmış karakterin adı, senaryo metninde gerçekten konuşmacı olarak geçmeli."""
        eksik = []
        for k in Karakter.objects.exclude(oyuncu=None).select_related('senaryo'):
            bloklar = replikleri_isaretle(k.senaryo.icerik, [k.ad])
            if not any(b.benim for b in bloklar):
                eksik.append((k.senaryo.baslik, k.ad))
        assert eksik == []

    def test_demo_sahnelerinin_kadro_onerisi_rol_dagilimiyla_ayni(self, demo):
        """GR-01 başarı ölçütü: önerilen oyuncular rol dağılımıyla aynı; yalnızca gerçekten oyuncusuz karakterler bildirilir."""
        atanmamis = {k[0] for s in veri.SENARYOLAR for k in s['karakterler']} - {k for _, k, _ in veri.ROL_DAGILIMI}
        oneri = ProvaFormu(topluluk=Topluluk.objects.get()).sahne_verisi()
        for senaryo in Senaryo.objects.all():
            sahneler = oneri[senaryo.pk]
            atanan = set(senaryo.karakterler.exclude(oyuncu=None).values_list('oyuncu_id', flat=True))
            assert len(sahneler) >= 2 and all(s['oyuncular'] for s in sahneler)
            assert set().union(*(s['oyuncular'] for s in sahneler)) == atanan
            assert set().union(*(s['oyuncusuz'] for s in sahneler)) <= atanmamis

    def test_demo_provalarinin_sahnesi_senaryoda_vardir(self, demo):
        sahneli = Prova.objects.exclude(sahne='').select_related('senaryo')
        assert sahneli.count() == 4
        for p in sahneli:
            assert p.sahne in [b for b, _ in sahnelere_ayir(p.senaryo.icerik)], (p.baslik, p.sahne)

    def test_demo_metinleri_gercek_kisi_veya_telifli_eser_icermez(self, demo):
        yasak = ('Shakespeare', 'Çehov', 'Haldun Taner', 'Ebru', 'Hoca')
        for s in Senaryo.objects.all():
            for kelime in yasak:
                assert kelime not in s.icerik and kelime not in s.ozet, (s.baslik, kelime)
        for u in User.objects.all():
            assert u.email.endswith('@ornek.test')
