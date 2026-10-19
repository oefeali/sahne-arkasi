"""Django yönetim paneli (/yonetim/): kayıtlı her modelin listesi ve düzenleme sayfası açılır."""
import pytest
from django.contrib import admin
from django.contrib.auth.models import Group, User
from django.urls import reverse
from django.utils.html import escape

from sahne.models import BildirimAboneligi, Hatirlatma, KarakterNotu, Mesaj, Yoklama
from tests.conftest import istemci


@pytest.fixture
def dolu_veri(prova, karakter, duyuru, gorev, oyuncu, yonetmen, topluluk):
    Yoklama.objects.create(prova=prova, kullanici=oyuncu, durum=Yoklama.EVET)
    Hatirlatma.objects.create(prova=prova, kullanici=oyuncu)
    KarakterNotu.objects.create(karakter=karakter, yazar=oyuncu, icerik='Ses alçak.')
    Mesaj.objects.create(topluluk=topluluk, yazar=yonetmen, metin='Yarın 19:00')
    BildirimAboneligi.objects.create(kullanici=oyuncu, endpoint='https://fcm.googleapis.com/fcm/send/x', p256dh='a', auth='b')
    Group.objects.create(name='Kulis')


@pytest.mark.parametrize('model', list(admin.site._registry), ids=lambda m: m.__name__)
def test_liste_ve_duzenleme_sayfasi(dolu_veri, model):
    c = istemci(User.objects.create_superuser('kok', 'kok@ornek.test', 'x'))
    meta = model._meta
    assert c.get(reverse(f'admin:{meta.app_label}_{meta.model_name}_changelist')).status_code == 200
    kayit = model.objects.first()
    yanit = c.get(reverse(f'admin:{meta.app_label}_{meta.model_name}_change', args=[kayit.pk]))
    assert yanit.status_code == 200
    assert str(kayit) and escape(str(kayit)) in yanit.content.decode()
