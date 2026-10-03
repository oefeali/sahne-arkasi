"""E-posta hatırlatma komutu: alıcı gizliliği, mükerrer önleme, pencere."""
from datetime import timedelta

from django.contrib.auth.models import User
from django.core import mail
from django.core.management import call_command
from django.utils import timezone

from sahne.models import Hatirlatma, Prova
from tests.conftest import kullanici_olustur, uye_yap


def yakin_prova(topluluk, saat_sonra=5, **ek):
    """`saat_sonra` saat sonra başlayan bir prova üretir (yerel saat dilimine göre)."""
    baslangic = timezone.localtime() + timedelta(hours=saat_sonra)
    return Prova.objects.create(
        topluluk=topluluk, baslik=ek.pop('baslik', 'Yakın prova'),
        tarih=baslangic.date(), saat=baslangic.time().replace(second=0, microsecond=0), **ek,
    )


class TestHatirlat:
    def test_her_katilimciya_ayri_eposta_gider(self, topluluk, oyuncu, oyuncu2):
        # gece yarısına yakın testlerde pencere dışına düşmemesi için 1 saat sonrası
        p = yakin_prova(topluluk, 1)
        p.katilimcilar.add(oyuncu, oyuncu2)
        call_command('prova_hatirlat')
        assert len(mail.outbox) == 2
        # Alıcı gizliliği: her iletide yalnızca TEK alıcı bulunmalı
        assert all(len(m.to) == 1 and not m.cc and not m.bcc for m in mail.outbox)
        assert {m.to[0] for m in mail.outbox} == {oyuncu.email, oyuncu2.email}
        assert Hatirlatma.objects.count() == 2

    def test_tekrar_calistirinca_mukerrer_gonderim_olmaz(self, topluluk, oyuncu):
        p = yakin_prova(topluluk, 1)
        p.katilimcilar.add(oyuncu)
        call_command('prova_hatirlat')
        call_command('prova_hatirlat')
        assert len(mail.outbox) == 1

    def test_sonradan_eklenen_katilimciya_gider_eskiye_gitmez(self, topluluk, oyuncu, oyuncu2):
        p = yakin_prova(topluluk, 1)
        p.katilimcilar.add(oyuncu)
        call_command('prova_hatirlat')
        p.katilimcilar.add(oyuncu2)
        call_command('prova_hatirlat')
        assert [m.to[0] for m in mail.outbox] == [oyuncu.email, oyuncu2.email]

    def test_dry_run_gondermez_kaydetmez(self, topluluk, oyuncu):
        p = yakin_prova(topluluk, 1)
        p.katilimcilar.add(oyuncu)
        call_command('prova_hatirlat', '--dry-run')
        assert mail.outbox == [] and Hatirlatma.objects.count() == 0

    def test_pencere_disindaki_provalar_atlanir(self, topluluk, oyuncu):
        uzak = yakin_prova(topluluk, 60, baslik='Uzak')
        uzak.katilimcilar.add(oyuncu)
        call_command('prova_hatirlat', '--saat', '24')
        assert mail.outbox == []

    def test_gecmis_provalar_atlanir(self, topluluk, oyuncu):
        gecmis = yakin_prova(topluluk, -3, baslik='Geçmiş')
        gecmis.katilimcilar.add(oyuncu)
        call_command('prova_hatirlat')
        assert mail.outbox == []

    def test_saat_parametresi_pencereyi_genisletir(self, topluluk, oyuncu):
        p = yakin_prova(topluluk, 40)
        p.katilimcilar.add(oyuncu)
        call_command('prova_hatirlat', '--saat', '48')
        assert len(mail.outbox) == 1

    def test_e_postasiz_katilimci_atlanir(self, topluluk):
        eposta_yok = kullanici_olustur('epostasiz', eposta=False)
        uye_yap(eposta_yok, topluluk, 'oyuncu')
        p = yakin_prova(topluluk, 1)
        p.katilimcilar.add(eposta_yok)
        call_command('prova_hatirlat')
        assert mail.outbox == []

    def test_eposta_icerigi(self, topluluk, oyuncu, senaryo):
        p = yakin_prova(topluluk, 1, yer='Ana Sahne', senaryo=senaryo)
        p.katilimcilar.add(oyuncu)
        call_command('prova_hatirlat')
        ileti = mail.outbox[0]
        assert 'Yakın prova' in ileti.subject
        assert 'Ana Sahne' in ileti.body and 'Son Perde' in ileti.body
        assert f'/provalar/{p.pk}/' in ileti.body

    def test_bir_alicinin_hatasi_digerlerini_durdurmaz(self, topluluk, oyuncu, oyuncu2, monkeypatch):
        from django.core.mail import EmailMessage
        gercek = EmailMessage.send

        def bozuk(self, *a, **k):
            if self.to == [oyuncu.email]:
                raise OSError('SMTP hatası')
            return gercek(self, *a, **k)

        monkeypatch.setattr(EmailMessage, 'send', bozuk)
        p = yakin_prova(topluluk, 1)
        p.katilimcilar.add(oyuncu, oyuncu2)
        call_command('prova_hatirlat')
        assert [m.to[0] for m in mail.outbox] == [oyuncu2.email]
        assert not Hatirlatma.objects.filter(kullanici=oyuncu).exists()  # başarısız olan yeniden denenebilir

    def test_hic_prova_yoksa_sessizce_biter(self, db):
        call_command('prova_hatirlat')
        assert mail.outbox == []

    def test_kullanici_silinince_kayit_temizlenir(self, topluluk, oyuncu):
        p = yakin_prova(topluluk, 1)
        p.katilimcilar.add(oyuncu)
        call_command('prova_hatirlat')
        User.objects.filter(pk=oyuncu.pk).delete()
        assert Hatirlatma.objects.count() == 0
