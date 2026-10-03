"""
Veri geçişi: tek topluluklu eski şemadaki kayıtları ilk Topluluk'a taşır.

- Tüm senaryo/prova/duyuru kayıtları varsayılan topluluğa bağlanır.
- Her kullanıcı için eski `Profil.rol` değeri bir `Uyelik` kaydına dönüştürülür.
- Aynı senaryoda yinelenen karakter adları, benzersizlik kısıtı eklenebilsin diye
  " (2)", " (3)" ekiyle ayrıştırılır.
Boş bir veritabanında hiçbir şey yapmaz.
"""
from django.db import migrations

VARSAYILAN_AD = 'Sahne Arkası Topluluğu'
GECERLI_ROLLER = {'yonetmen', 'oyuncu', 'teknik'}


def ileri(apps, schema_editor):
    User = apps.get_model('auth', 'User')
    Profil = apps.get_model('sahne', 'Profil')
    Topluluk = apps.get_model('sahne', 'Topluluk')
    Uyelik = apps.get_model('sahne', 'Uyelik')
    Senaryo = apps.get_model('sahne', 'Senaryo')
    Prova = apps.get_model('sahne', 'Prova')
    Duyuru = apps.get_model('sahne', 'Duyuru')
    Karakter = apps.get_model('sahne', 'Karakter')

    veri_var = (
        User.objects.exists() or Senaryo.objects.exists()
        or Prova.objects.exists() or Duyuru.objects.exists()
    )
    if not veri_var:
        return

    topluluk = Topluluk.objects.create(
        ad=VARSAYILAN_AD,
        aciklama='Eski sürümden otomatik taşınan topluluk.',
    )

    # Profili olmayan hesaplar (ör. yarım kalmış bir kayıt) için eksik profili tamamla
    for profilsiz in User.objects.filter(profil__isnull=True):
        Profil.objects.create(kullanici=profilsiz)

    roller = {p.kullanici_id: p.rol for p in Profil.objects.all()}
    for kullanici in User.objects.all():
        rol = roller.get(kullanici.pk, 'oyuncu')
        if rol not in GECERLI_ROLLER:
            rol = 'oyuncu'
        Uyelik.objects.create(kullanici=kullanici, topluluk=topluluk, rol=rol)

    Senaryo.objects.filter(topluluk__isnull=True).update(topluluk=topluluk)
    Prova.objects.filter(topluluk__isnull=True).update(topluluk=topluluk)
    Duyuru.objects.filter(topluluk__isnull=True).update(topluluk=topluluk)

    gorulen = set()
    for karakter in Karakter.objects.order_by('pk'):
        anahtar = (karakter.senaryo_id, karakter.ad)
        if anahtar in gorulen:
            sayac = 2
            while (karakter.senaryo_id, f'{karakter.ad} ({sayac})') in gorulen:
                sayac += 1
            karakter.ad = f'{karakter.ad} ({sayac})'[:120]
            karakter.save(update_fields=['ad'])
            anahtar = (karakter.senaryo_id, karakter.ad)
        gorulen.add(anahtar)


def geri(apps, schema_editor):
    """Geri alma: üyelik rolünü eski Profil.rol alanına yazar (teknik → oyuncu)."""
    Profil = apps.get_model('sahne', 'Profil')
    Uyelik = apps.get_model('sahne', 'Uyelik')
    for uyelik in Uyelik.objects.order_by('pk'):
        rol = 'yonetmen' if uyelik.rol == 'yonetmen' else 'oyuncu'
        Profil.objects.filter(kullanici_id=uyelik.kullanici_id).update(rol=rol)


class Migration(migrations.Migration):

    dependencies = [
        ('sahne', '0004_topluluk_yoklama_gorev'),
    ]

    operations = [
        migrations.RunPython(ileri, geri),
    ]
