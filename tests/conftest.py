"""Ortak test fixture'ları."""
from datetime import time, timedelta

import pytest
from django.contrib.auth.models import User
from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client
from django.utils import timezone

from sahne.models import (
    Duyuru,
    Gorev,
    Karakter,
    Prova,
    Senaryo,
    SenaryoSurum,
    Topluluk,
    Uyelik,
)

PAROLA = 'Test-parola-2026!'

OYUN_METNI = """SON PERDE
Kısa deneme metni

1. PERDE — 1. SAHNE
Bir kulis. NURAY klasörle girer.

NURAY
Kırk dakikamız var ve perde ipi bulunamadı.

FERİT
Perde ipsiz de açılır Nuray Hanım.

NURAY
Bu bir espri mi, teknik rapor mu?

KEMAL
Işıklar!"""


@pytest.fixture(autouse=True)
def _onbellegi_temizle():
    """Kaba kuvvet sayaçları testler arasında sızmasın."""
    cache.clear()
    yield
    cache.clear()


def kullanici_olustur(kadi, ad='Test', eposta=True):
    return User.objects.create_user(
        kadi, f'{kadi}@ornek.test' if eposta else '', PAROLA,
        first_name=ad, last_name=kadi.title(),
    )


def uye_yap(kullanici, topluluk, rol):
    return Uyelik.objects.create(kullanici=kullanici, topluluk=topluluk, rol=rol)


def istemci(kullanici):
    """Kullanıcı için ayrı, oturum açmış bir test istemcisi döndürür."""
    c = Client()
    c.force_login(kullanici)
    return c


@pytest.fixture
def topluluk(db):
    return Topluluk.objects.create(ad='Kandil Sahne', aciklama='Deneme topluluğu')


@pytest.fixture
def yonetmen(topluluk):
    u = kullanici_olustur('deniz', 'Deniz')
    uye_yap(u, topluluk, Uyelik.YONETMEN)
    return u


@pytest.fixture
def yonetmen2(topluluk):
    u = kullanici_olustur('selim', 'Selim')
    uye_yap(u, topluluk, Uyelik.YONETMEN)
    return u


@pytest.fixture
def oyuncu(topluluk):
    u = kullanici_olustur('aylin', 'Aylin')
    uye_yap(u, topluluk, Uyelik.OYUNCU)
    return u


@pytest.fixture
def oyuncu2(topluluk):
    u = kullanici_olustur('bora', 'Bora')
    uye_yap(u, topluluk, Uyelik.OYUNCU)
    return u


@pytest.fixture
def teknik(topluluk):
    u = kullanici_olustur('tuna', 'Tuna')
    uye_yap(u, topluluk, Uyelik.TEKNIK)
    return u


@pytest.fixture
def yabanci(db):
    """Hiçbir topluluğa üye olmayan kayıtlı kullanıcı."""
    return kullanici_olustur('yabanci', 'Yabancı')


@pytest.fixture
def yonetmen_c(yonetmen):
    return istemci(yonetmen)


@pytest.fixture
def oyuncu_c(oyuncu):
    return istemci(oyuncu)


@pytest.fixture
def senaryo(topluluk, yonetmen):
    s = Senaryo.objects.create(
        topluluk=topluluk, baslik='Son Perde', ozet='Kısa deneme',
        icerik=OYUN_METNI, versiyon='1.0', yukleyen=yonetmen,
    )
    SenaryoSurum.objects.create(
        senaryo=s, versiyon='1.0', icerik=s.icerik,
        degisiklik_notu='İlk sürüm', olusturan=yonetmen,
    )
    return s


@pytest.fixture
def karakter(senaryo, oyuncu):
    return Karakter.objects.create(
        senaryo=senaryo, ad='Nuray', grup='Yönetim', oyuncu=oyuncu
    )


@pytest.fixture
def prova(topluluk, yonetmen, oyuncu, senaryo):
    p = Prova.objects.create(
        topluluk=topluluk, baslik='Sahne 1 çalışması',
        tarih=timezone.localdate() + timedelta(days=1),
        saat=time(19, 0), bitis_saati=time(21, 0), yer='Ana Sahne',
        senaryo=senaryo, olusturan=yonetmen,
    )
    p.katilimcilar.add(oyuncu)
    return p


@pytest.fixture
def gecmis_prova(topluluk, yonetmen, oyuncu):
    p = Prova.objects.create(
        topluluk=topluluk, baslik='Geçmiş prova',
        tarih=timezone.localdate() - timedelta(days=3),
        saat=time(19, 0), yer='Stüdyo', olusturan=yonetmen,
    )
    p.katilimcilar.add(oyuncu)
    return p


@pytest.fixture
def duyuru(topluluk, yonetmen):
    return Duyuru.objects.create(
        topluluk=topluluk, baslik='Önemli', icerik='Cuma gecikmeyin.', yayinlayan=yonetmen
    )


@pytest.fixture
def gorev(topluluk, yonetmen, teknik):
    return Gorev.objects.create(
        topluluk=topluluk, baslik='Perde ipi', kategori='dekor',
        atanan=teknik, olusturan=yonetmen,
        son_tarih=timezone.localdate() + timedelta(days=5),
    )


@pytest.fixture
def diger(db):
    """Tamamen ayrı, içerikli ikinci bir topluluk (yalıtım testleri için)."""
    t = Topluluk.objects.create(ad='Başka Topluluk')
    y = kullanici_olustur('baskayonetmen', 'Başka')
    uye_yap(y, t, Uyelik.YONETMEN)
    o = kullanici_olustur('baskaoyuncu', 'Oyuncu')
    uye_yap(o, t, Uyelik.OYUNCU)
    s = Senaryo.objects.create(topluluk=t, baslik='Gizli Oyun', icerik=OYUN_METNI, yukleyen=y)
    SenaryoSurum.objects.create(senaryo=s, versiyon='1.0', icerik=s.icerik, olusturan=y)
    k = Karakter.objects.create(senaryo=s, ad='Gizli Karakter', oyuncu=o)
    p = Prova.objects.create(
        topluluk=t, baslik='Gizli prova', tarih=timezone.localdate() + timedelta(days=2),
        saat=time(18, 0), olusturan=y,
    )
    p.katilimcilar.add(o)
    d = Duyuru.objects.create(topluluk=t, baslik='Gizli duyuru', icerik='x', yayinlayan=y)
    g = Gorev.objects.create(topluluk=t, baslik='Gizli görev', olusturan=y)
    return {
        'topluluk': t, 'yonetmen': y, 'oyuncu': o, 'senaryo': s,
        'karakter': k, 'prova': p, 'duyuru': d, 'gorev': g,
    }


def pdf_dosyasi(ad='oyun.pdf', boyut=0):
    icerik = b'%PDF-1.4\n' + b'x' * boyut
    return SimpleUploadedFile(ad, icerik, content_type='application/pdf')
