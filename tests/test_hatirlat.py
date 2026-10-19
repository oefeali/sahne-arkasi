"""E-posta hatırlatma komutu: alıcı gizliliği, mükerrer önleme, pencere; zamanlayıcı ucu (GR-04)."""
from datetime import timedelta
from pathlib import Path

import pytest
from django.contrib.auth.models import User
from django.core import mail
from django.core.management import call_command
from django.test import Client
from django.urls import reverse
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


ANAHTAR = 'zamanlayici-anahtari-yalnizca-test'


@pytest.fixture
def anahtarli(settings):
    settings.SA_ZAMANLAYICI_ANAHTARI = ANAHTAR


def hatirlat(istemci, anahtar=ANAHTAR, yontem='post'):
    basliklar = {} if anahtar is None else {'Authorization': f'Bearer {anahtar}'}
    return getattr(istemci, yontem)(reverse('sahne:zamanlayici_hatirlat'), headers=basliklar)


class TestZamanlayiciUcu:
    """GitHub Actions'ın saatlik çağırdığı uç: komutu yalnızca doğru anahtarla, bir kez çalıştırır."""

    def test_anahtar_ayarlanmamissa_uc_yok(self, client, settings, topluluk, oyuncu):
        settings.SA_ZAMANLAYICI_ANAHTARI = ''
        yakin_prova(topluluk, 1).katilimcilar.add(oyuncu)
        assert hatirlat(client, '').status_code == 404
        assert hatirlat(client, '', yontem='get').status_code == 404
        assert mail.outbox == []

    @pytest.mark.parametrize('anahtar', [None, '', 'yanlis', ANAHTAR + 'x', ANAHTAR[:-1], 'ğüşİ'])
    def test_eksik_veya_yanlis_anahtar_reddedilir(self, client, anahtarli, topluluk, oyuncu, anahtar):
        yakin_prova(topluluk, 1).katilimcilar.add(oyuncu)
        assert hatirlat(client, anahtar).status_code == 403
        assert mail.outbox == [] and Hatirlatma.objects.count() == 0

    def test_get_ile_calismaz(self, client, anahtarli, topluluk, oyuncu):
        yakin_prova(topluluk, 1).katilimcilar.add(oyuncu)
        assert hatirlat(client, yontem='get').status_code == 405
        assert mail.outbox == []

    def test_bir_kez_gonderir_ikinci_cagri_tekrarlamaz(self, anahtarli, topluluk, oyuncu, oyuncu2):
        yakin_prova(topluluk, 1).katilimcilar.add(oyuncu, oyuncu2)
        istemci = Client(enforce_csrf_checks=True)  # zamanlayıcının çerezi/CSRF belirteci yok
        ilk = hatirlat(istemci)
        assert ilk.status_code == 200 and '2 kişiye hatırlatma gönderildi' in ilk.content.decode()
        assert sorted(m.to[0] for m in mail.outbox) == sorted([oyuncu.email, oyuncu2.email])
        ikinci = hatirlat(istemci)
        assert ikinci.status_code == 200 and '0 kişiye hatırlatma gönderildi' in ikinci.content.decode()
        assert len(mail.outbox) == 2 and Hatirlatma.objects.count() == 2

    def test_ip_basina_saatlik_sinir(self, client, anahtarli, db):
        for _ in range(10):
            assert hatirlat(client).status_code == 200
        assert hatirlat(client).status_code == 429

    def test_is_akisi_saatlik_ve_anahtari_gizli_degerden_alir(self):
        metin = (Path(__file__).resolve().parent.parent / '.github/workflows/hatirlat.yml').read_text(encoding='utf-8')
        assert 'cron: "17 * * * *"' in metin and 'workflow_dispatch' in metin
        assert 'ANAHTAR: ${{ secrets.SA_ZAMANLAYICI_ANAHTARI }}' in metin
        assert '-X POST -H "Authorization: Bearer $ANAHTAR"' in metin
        assert f'"$SITE{reverse("sahne:zamanlayici_hatirlat")}"' in metin
