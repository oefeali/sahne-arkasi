"""
SAHNE ARKASI — veri modelleri.

Hiyerarşi:
    Topluluk ──< Uyelik >── User            (rol topluluk bazlıdır)
    Topluluk ──< Senaryo ──< SenaryoSurum
                        └──< Karakter ──< KarakterNotu
    Topluluk ──< Prova ──< Yoklama          (RSVP)
    Topluluk ──< Duyuru
    Topluluk ──< Gorev                      (teknik ekip görev panosu)
    Topluluk ──< Mesaj                      (topluluk sohbeti)
"""
import os
import secrets
import uuid
from datetime import datetime, timedelta

from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.db import models
from django.urls import reverse
from django.utils import timezone

from .validators import senaryo_dosyasi_dogrula

# Davet kodlarında karıştırılabilen karakterler (0/O, 1/I/L) kullanılmaz
_DAVET_ALFABE = 'ABCDEFGHJKMNPQRSTUVWXYZ23456789'
DAVET_KODU_UZUNLUK = 8

# Bitiş saati girilmemiş provalar için çakışma hesabında varsayılan süre
VARSAYILAN_PROVA_SURESI = timedelta(hours=2)


def davet_kodu_uret():
    return ''.join(secrets.choice(_DAVET_ALFABE) for _ in range(DAVET_KODU_UZUNLUK))


def senaryo_dosya_yolu(instance, filename):
    """Yüklenen dosyaya tahmin edilemez ad verir; özgün ad ayrıca saklanır."""
    uzanti = os.path.splitext(filename)[1].lower()
    return f'senaryolar/{uuid.uuid4().hex}{uzanti}'


# ---------------------------------------------------------------------------
# Topluluk ve üyelik
# ---------------------------------------------------------------------------
class Topluluk(models.Model):
    """Bir tiyatro topluluğu / kulüp. Tüm içerik bir topluluğa aittir."""

    ad = models.CharField('Topluluk adı', max_length=120)
    aciklama = models.TextField('Kısa tanıtım', blank=True)
    davet_kodu = models.CharField(
        'Davet kodu', max_length=24, unique=True, default=davet_kodu_uret,
        editable=False,
    )
    olusturma_tarihi = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Topluluk'
        verbose_name_plural = 'Topluluklar'
        ordering = ['ad']

    def __str__(self):
        return self.ad

    def davet_kodunu_yenile(self):
        self.davet_kodu = davet_kodu_uret()
        self.save(update_fields=['davet_kodu'])

    @property
    def yonetmen_sayisi(self):
        return self.uyelikler.filter(rol=Uyelik.YONETMEN).count()


class Uyelik(models.Model):
    """Bir kullanıcının bir topluluktaki rolü."""

    YONETMEN = 'yonetmen'
    OYUNCU = 'oyuncu'
    TEKNIK = 'teknik'
    ROL_SECENEKLERI = [
        (YONETMEN, 'Yönetmen'),
        (OYUNCU, 'Oyuncu'),
        (TEKNIK, 'Teknik ekip'),
    ]

    kullanici = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name='uyelikler'
    )
    topluluk = models.ForeignKey(
        Topluluk, on_delete=models.CASCADE, related_name='uyelikler'
    )
    rol = models.CharField(max_length=20, choices=ROL_SECENEKLERI, default=OYUNCU)
    katilma_tarihi = models.DateTimeField(auto_now_add=True)
    # Bu toplulukta okunan son sohbet mesajının kimliği (okunmamış rozeti için; 0 = hiç)
    son_okunan_mesaj = models.PositiveBigIntegerField(default=0, editable=False)

    class Meta:
        verbose_name = 'Üyelik'
        verbose_name_plural = 'Üyelikler'
        ordering = ['topluluk', 'rol', 'kullanici__username']
        constraints = [
            models.UniqueConstraint(
                fields=['kullanici', 'topluluk'], name='benzersiz_uyelik'
            ),
        ]

    def __str__(self):
        return f'{self.kullanici} @ {self.topluluk} ({self.get_rol_display()})'

    @property
    def yonetmen_mi(self):
        return self.rol == self.YONETMEN


class Profil(models.Model):
    """Kullanıcıya bağlı görünüm bilgileri (rol artık Üyelik'tedir)."""

    kullanici = models.OneToOneField(
        User, on_delete=models.CASCADE, related_name='profil'
    )
    sahne_adi = models.CharField(
        max_length=120, blank=True, help_text='Sahnede/afişte kullanılan ad'
    )
    biyografi = models.TextField(blank=True)
    # Takvim aboneliği (iCal) bağlantısındaki gizli anahtar
    takvim_anahtari = models.CharField(
        max_length=43, unique=True, null=True, blank=True, editable=False
    )

    class Meta:
        verbose_name = 'Profil'
        verbose_name_plural = 'Profiller'

    def __str__(self):
        return f'{self.goruntulenecek_ad} (@{self.kullanici.username})'

    @property
    def goruntulenecek_ad(self):
        return (
            self.sahne_adi
            or self.kullanici.get_full_name()
            or self.kullanici.username
        )

    def takvim_anahtarini_yenile(self):
        self.takvim_anahtari = secrets.token_urlsafe(24)
        self.save(update_fields=['takvim_anahtari'])
        return self.takvim_anahtari

    def takvim_anahtarini_getir(self):
        """Yoksa üretir; iCal bağlantısı ilk istendiğinde oluşturulur."""
        return self.takvim_anahtari or self.takvim_anahtarini_yenile()


# ---------------------------------------------------------------------------
# Senaryo
# ---------------------------------------------------------------------------
class Senaryo(models.Model):
    """Oyun metni / senaryo. Sürüm takibi ile birlikte tutulur."""

    topluluk = models.ForeignKey(
        Topluluk, on_delete=models.CASCADE, related_name='senaryolar'
    )
    baslik = models.CharField('Başlık', max_length=200)
    ozet = models.TextField('Özet', blank=True)
    icerik = models.TextField('Metin (oyun içeriği)', blank=True)
    dosya = models.FileField(
        'Dosya (PDF vb.)', upload_to=senaryo_dosya_yolu, blank=True, null=True,
        validators=[senaryo_dosyasi_dogrula],
    )
    dosya_adi = models.CharField(max_length=255, blank=True, editable=False)
    versiyon = models.CharField('Sürüm', max_length=20, default='1.0')
    yukleyen = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='yuklenen_senaryolar'
    )
    olusturma_tarihi = models.DateTimeField(auto_now_add=True)
    guncelleme_tarihi = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Senaryo'
        verbose_name_plural = 'Senaryolar'
        ordering = ['-guncelleme_tarihi']

    def __str__(self):
        return f'{self.baslik} (v{self.versiyon})'

    def save(self, *args, **kwargs):
        # Yeni yüklenen dosyanın özgün adını sakla; dosya kaldırıldıysa temizle
        if self.dosya and not getattr(self.dosya, '_committed', True):
            self.dosya_adi = os.path.basename(self.dosya.name)[:255]
        elif not self.dosya:
            self.dosya_adi = ''
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse('sahne:senaryo_detay', kwargs={'pk': self.pk})


class SenaryoSurum(models.Model):
    """
    Bir senaryonun belirli bir andaki anlık görüntüsü (sürüm geçmişi).

    Metnin yanı sıra o sürümdeki dosya da saklanır; böylece eski PDF'ler
    kaybolmaz ve bir sürüme geri dönülebilir.
    """

    senaryo = models.ForeignKey(
        Senaryo, on_delete=models.CASCADE, related_name='surumler'
    )
    versiyon = models.CharField('Sürüm', max_length=20)
    icerik = models.TextField('Metin (anlık görüntü)', blank=True)
    dosya = models.FileField(
        'Dosya (anlık görüntü)', upload_to=senaryo_dosya_yolu, blank=True, null=True
    )
    dosya_adi = models.CharField(max_length=255, blank=True)
    degisiklik_notu = models.CharField(
        'Değişiklik notu', max_length=255, blank=True,
        help_text='Bu sürümde ne değişti?'
    )
    olusturan = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='senaryo_surumleri'
    )
    olusturma_tarihi = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Senaryo sürümü'
        verbose_name_plural = 'Senaryo sürümleri'
        ordering = ['-olusturma_tarihi', '-pk']

    def __str__(self):
        return f'{self.senaryo.baslik} · v{self.versiyon} · {self.olusturma_tarihi:%d.%m.%Y %H:%M}'


# ---------------------------------------------------------------------------
# Prova ve yoklama
# ---------------------------------------------------------------------------
class Prova(models.Model):
    """Yönetmen tarafından planlanan prova; oyuncular katılımcı olarak atanır."""

    topluluk = models.ForeignKey(
        Topluluk, on_delete=models.CASCADE, related_name='provalar'
    )
    baslik = models.CharField('Başlık', max_length=200)
    aciklama = models.TextField('Açıklama', blank=True)
    tarih = models.DateField('Tarih', db_index=True)
    saat = models.TimeField('Başlangıç saati')
    bitis_saati = models.TimeField('Bitiş saati', null=True, blank=True)
    yer = models.CharField('Yer / Sahne', max_length=200, blank=True)
    senaryo = models.ForeignKey(
        Senaryo, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='provalar'
    )
    sahne = models.CharField(
        'Sahne', max_length=200, blank=True,
        help_text='Çalışılacak sahne (ör. 1. PERDE — 2. SAHNE); senaryodaki başlıklardan seçilir.'
    )
    katilimcilar = models.ManyToManyField(
        User, related_name='provalar', blank=True, verbose_name='Katılımcılar'
    )
    olusturan = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='olusturulan_provalar'
    )
    olusturma_tarihi = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Prova'
        verbose_name_plural = 'Provalar'
        ordering = ['tarih', 'saat']

    def __str__(self):
        return f'{self.baslik} — {self.tarih:%d.%m.%Y} {self.saat:%H:%M}'

    def get_absolute_url(self):
        return reverse('sahne:prova_detay', kwargs={'pk': self.pk})

    def clean(self):
        if self.bitis_saati and self.saat and self.bitis_saati <= self.saat:
            raise ValidationError(
                {'bitis_saati': 'Bitiş saati başlangıçtan sonra olmalıdır.'}
            )

    @property
    def baslangic(self):
        """Tarih + saat birleşik datetime (saat dilimi farkında)."""
        return timezone.make_aware(datetime.combine(self.tarih, self.saat))

    @property
    def bitis(self):
        """Bitiş saati yoksa varsayılan süre kadar sonrası varsayılır."""
        if self.bitis_saati:
            return timezone.make_aware(datetime.combine(self.tarih, self.bitis_saati))
        return self.baslangic + VARSAYILAN_PROVA_SURESI

    @property
    def gecti_mi(self):
        return self.baslangic < timezone.now()

    @property
    def kalan_gun(self):
        return (self.tarih - timezone.localdate()).days

    @property
    def yaklasiyor_mu(self):
        """Önümüzdeki 3 gün içinde mi? (Hatırlatma bildirimi için)."""
        return not self.gecti_mi and 0 <= self.kalan_gun <= 3


class Yoklama(models.Model):
    """Bir katılımcının provaya katılım yanıtı (RSVP)."""

    EVET = 'evet'
    HAYIR = 'hayir'
    BELKI = 'belki'
    DURUM_SECENEKLERI = [
        (EVET, 'Katılıyorum'),
        (BELKI, 'Belki'),
        (HAYIR, 'Katılamıyorum'),
    ]

    prova = models.ForeignKey(
        Prova, on_delete=models.CASCADE, related_name='yoklamalar'
    )
    kullanici = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name='yoklamalar'
    )
    durum = models.CharField(max_length=10, choices=DURUM_SECENEKLERI)
    not_metni = models.CharField('Not', max_length=200, blank=True)
    guncelleme_tarihi = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Yoklama'
        verbose_name_plural = 'Yoklamalar'
        constraints = [
            models.UniqueConstraint(
                fields=['prova', 'kullanici'], name='benzersiz_yoklama'
            ),
        ]

    def __str__(self):
        return f'{self.kullanici} → {self.prova}: {self.get_durum_display()}'


class Hatirlatma(models.Model):
    """Gönderilmiş e-posta hatırlatmalarının kaydı (mükerrer gönderimi önler)."""

    prova = models.ForeignKey(
        Prova, on_delete=models.CASCADE, related_name='hatirlatmalar'
    )
    kullanici = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name='hatirlatmalar'
    )
    gonderim_tarihi = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Hatırlatma'
        verbose_name_plural = 'Hatırlatmalar'
        constraints = [
            models.UniqueConstraint(
                fields=['prova', 'kullanici'], name='benzersiz_hatirlatma'
            ),
        ]

    def __str__(self):
        return f'{self.kullanici} ← {self.prova}'


# ---------------------------------------------------------------------------
# Karakter ağacı
# ---------------------------------------------------------------------------
class Karakter(models.Model):
    """Senaryodaki bir karakter; bir oyuncuya atanabilir (Karakter Ağacı)."""

    ad = models.CharField('Karakter adı', max_length=120)
    grup = models.CharField(
        'Küme / Dal', max_length=80, blank=True,
        help_text='Karakterin ait olduğu küme (ör. Periler, Âşıklar, Saray). '
                  'Karakter Ağacı bu kümelere göre dallanır.'
    )
    aciklama = models.TextField('Karakter açıklaması', blank=True)
    senaryo = models.ForeignKey(
        Senaryo, on_delete=models.CASCADE, related_name='karakterler'
    )
    oyuncu = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='karakterler', verbose_name='Canlandıran oyuncu'
    )
    olusturma_tarihi = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Karakter'
        verbose_name_plural = 'Karakterler'
        ordering = ['grup', 'ad']
        constraints = [
            models.UniqueConstraint(
                fields=['senaryo', 'ad'], name='benzersiz_karakter_adi_senaryoda'
            ),
        ]

    def __str__(self):
        return self.ad

    def get_absolute_url(self):
        return reverse('sahne:karakter_detay', kwargs={'pk': self.pk})


class KarakterNotu(models.Model):
    """
    Bir üyenin karakter hakkında aldığı not.

    `paylasimli=True` ise topluluğun diğer üyeleri de bu notu okuyabilir.
    """

    karakter = models.ForeignKey(
        Karakter, on_delete=models.CASCADE, related_name='notlar'
    )
    yazar = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name='karakter_notlari'
    )
    baslik = models.CharField('Başlık', max_length=200, blank=True)
    icerik = models.TextField('Not')
    paylasimli = models.BooleanField(
        'Ekip ile paylaş', default=True,
        help_text='İşaretliyse topluluktaki diğer üyeler bu notu görebilir.'
    )
    olusturma_tarihi = models.DateTimeField(auto_now_add=True)
    guncelleme_tarihi = models.DateTimeField(null=True, blank=True, editable=False)

    class Meta:
        verbose_name = 'Karakter notu'
        verbose_name_plural = 'Karakter notları'
        ordering = ['-olusturma_tarihi']

    def __str__(self):
        return f'{self.karakter.ad} · {self.yazar.username}'


# ---------------------------------------------------------------------------
# Duyuru ve görev panosu
# ---------------------------------------------------------------------------
class Duyuru(models.Model):
    """Yönetmenin tüm topluluğa yaptığı genel duyuru."""

    topluluk = models.ForeignKey(
        Topluluk, on_delete=models.CASCADE, related_name='duyurular'
    )
    baslik = models.CharField('Başlık', max_length=200)
    icerik = models.TextField('İçerik')
    yayinlayan = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='duyurular'
    )
    olusturma_tarihi = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Duyuru'
        verbose_name_plural = 'Duyurular'
        ordering = ['-olusturma_tarihi']

    def __str__(self):
        return self.baslik


class Mesaj(models.Model):
    """Topluluk sohbetindeki bir mesaj; yalnızca o topluluğun üyeleri görür."""

    MAKS_UZUNLUK = 1000

    topluluk = models.ForeignKey(
        Topluluk, on_delete=models.CASCADE, related_name='mesajlar'
    )
    # Hesap silinince mesajları da silinir (kişisel içerik, karakter notları gibi)
    yazar = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name='mesajlar'
    )
    metin = models.CharField('Mesaj', max_length=MAKS_UZUNLUK)
    olusturma_tarihi = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Sohbet mesajı'
        verbose_name_plural = 'Sohbet mesajları'
        ordering = ['pk']

    def __str__(self):
        return f'{self.yazar} @ {self.topluluk}: {self.metin[:40]}'


class BildirimAboneligi(models.Model):
    """Bir cihazın Web Push aboneliği (GR-02/03 m3): tarayıcının push servisindeki adresi ve şifreleme anahtarları."""

    kullanici = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name='bildirim_abonelikleri'
    )
    endpoint = models.URLField(max_length=500, unique=True)
    p256dh = models.CharField(max_length=100)
    auth = models.CharField(max_length=50)
    olusturma_tarihi = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Bildirim aboneliği'
        verbose_name_plural = 'Bildirim abonelikleri'

    def __str__(self):
        return f'{self.kullanici} @ {self.endpoint.split("/")[2]}'


class Gorev(models.Model):
    """Teknik ekip / prodüksiyon görevi (kostüm, dekor, ışık, ses…)."""

    YAPILACAK = 'yapilacak'
    DEVAM = 'devam'
    TAMAM = 'tamam'
    DURUM_SECENEKLERI = [
        (YAPILACAK, 'Yapılacak'),
        (DEVAM, 'Devam ediyor'),
        (TAMAM, 'Tamamlandı'),
    ]

    KATEGORI_SECENEKLERI = [
        ('kostum', 'Kostüm'),
        ('dekor', 'Dekor'),
        ('isik', 'Işık'),
        ('ses', 'Ses / Müzik'),
        ('aksesuar', 'Aksesuar'),
        ('organizasyon', 'Organizasyon'),
        ('diger', 'Diğer'),
    ]

    topluluk = models.ForeignKey(
        Topluluk, on_delete=models.CASCADE, related_name='gorevler'
    )
    baslik = models.CharField('Görev', max_length=200)
    aciklama = models.TextField('Açıklama', blank=True)
    kategori = models.CharField(
        'Kategori', max_length=20, choices=KATEGORI_SECENEKLERI, default='diger'
    )
    durum = models.CharField(
        'Durum', max_length=12, choices=DURUM_SECENEKLERI, default=YAPILACAK
    )
    atanan = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='gorevler', verbose_name='Sorumlu'
    )
    son_tarih = models.DateField('Son tarih', null=True, blank=True)
    senaryo = models.ForeignKey(
        Senaryo, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='gorevler', verbose_name='İlgili oyun'
    )
    olusturan = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='olusturulan_gorevler'
    )
    olusturma_tarihi = models.DateTimeField(auto_now_add=True)
    guncelleme_tarihi = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Görev'
        verbose_name_plural = 'Görevler'
        ordering = ['son_tarih', '-olusturma_tarihi']

    def __str__(self):
        return self.baslik

    @property
    def gecikti_mi(self):
        return (
            self.durum != self.TAMAM
            and self.son_tarih is not None
            and self.son_tarih < timezone.localdate()
        )
