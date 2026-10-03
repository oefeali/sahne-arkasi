"""
Veri geçişi testi: eski (tek topluluklu) şemadaki kayıtlar 0004–0006 ile yeni şemaya
kayıpsız taşınmalı. Gerçek bir eski veritabanı kopyasıyla da elle doğrulanmıştır.
"""
import pytest
from django.db import connection
from django.db.migrations.executor import MigrationExecutor

ESKI = [('sahne', '0003_alter_karakter_options_karakter_grup')]
YENI = [('sahne', '0006_topluluk_zorunlu_rol_kaldir')]


def gec(hedef):
    yurutucu = MigrationExecutor(connection)
    yurutucu.migrate(hedef)
    return MigrationExecutor(connection).loader.project_state(hedef).apps


@pytest.fixture
def eski_sema(transactional_db):
    apps = gec(ESKI)
    yield apps
    gec(YENI)   # sonraki testler için en güncel şemaya dön


def test_eski_veri_ilk_topluluga_tasinir(eski_sema):
    apps = eski_sema
    User = apps.get_model('auth', 'User')
    Profil = apps.get_model('sahne', 'Profil')
    Senaryo = apps.get_model('sahne', 'Senaryo')
    Karakter = apps.get_model('sahne', 'Karakter')
    Prova = apps.get_model('sahne', 'Prova')
    Duyuru = apps.get_model('sahne', 'Duyuru')

    yonetmen = User.objects.create(username='eskiyonetmen')
    oyuncu = User.objects.create(username='eskioyuncu')
    tuhaf = User.objects.create(username='tuhaf')
    Profil.objects.filter(kullanici=yonetmen).update(rol='yonetmen')
    Profil.objects.filter(kullanici=tuhaf).update(rol='bilinmeyen')  # geçersiz rol → oyuncu
    # sinyaller tarihsel modelde çalışmaz; profilleri kendimiz oluşturalım
    for u, rol in ((yonetmen, 'yonetmen'), (oyuncu, 'oyuncu'), (tuhaf, 'bilinmeyen')):
        Profil.objects.update_or_create(kullanici=u, defaults={'rol': rol})

    # Yarım kalmış bir kayıttan arta kalan, profili olmayan hesap
    profilsiz = User.objects.create(username='profilsiz')

    senaryo = Senaryo.objects.create(baslik='Eski Oyun', icerik='x')
    Karakter.objects.create(senaryo=senaryo, ad='Ali')
    Karakter.objects.create(senaryo=senaryo, ad='Ali')      # yinelenen ad → ayrıştırılmalı
    Karakter.objects.create(senaryo=senaryo, ad='Ali')
    Prova.objects.create(baslik='Eski prova', tarih='2026-01-01', saat='10:00')
    Duyuru.objects.create(baslik='Eski duyuru', icerik='x')

    yeni = gec(YENI)
    Topluluk = yeni.get_model('sahne', 'Topluluk')
    Uyelik = yeni.get_model('sahne', 'Uyelik')

    assert Topluluk.objects.count() == 1
    topluluk = Topluluk.objects.get()
    roller = dict(Uyelik.objects.values_list('kullanici__username', 'rol'))
    assert roller == {
        'eskiyonetmen': 'yonetmen', 'eskioyuncu': 'oyuncu', 'tuhaf': 'oyuncu', 'profilsiz': 'oyuncu',
    }
    # eksik profil tamamlandı
    assert yeni.get_model('sahne', 'Profil').objects.filter(kullanici_id=profilsiz.pk).exists()
    for model in ('Senaryo', 'Prova', 'Duyuru'):
        assert list(yeni.get_model('sahne', model).objects.values_list('topluluk_id', flat=True)) == [topluluk.pk]
    adlar = sorted(yeni.get_model('sahne', 'Karakter').objects.values_list('ad', flat=True))
    assert adlar == ['Ali', 'Ali (2)', 'Ali (3)']
    assert not hasattr(yeni.get_model('sahne', 'Profil'), 'rol')


def test_bos_veritabaninda_topluluk_olusturulmaz(eski_sema):
    yeni = gec(YENI)
    assert yeni.get_model('sahne', 'Topluluk').objects.count() == 0
