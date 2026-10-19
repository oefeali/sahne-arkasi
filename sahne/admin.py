"""SAHNE ARKASI — yönetim paneli (Django admin) kayıtları."""
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as VarsayilanUserAdmin
from django.contrib.auth.models import User

from .forms import YonetimGirisFormu
from .models import (
    BildirimAboneligi,
    Duyuru,
    Gorev,
    Hatirlatma,
    Karakter,
    KarakterNotu,
    Mesaj,
    Profil,
    Prova,
    Senaryo,
    SenaryoSurum,
    Topluluk,
    Uyelik,
    Yoklama,
)


class ProfilInline(admin.StackedInline):
    model = Profil
    can_delete = False
    verbose_name_plural = 'Profil'


class UyelikInline(admin.TabularInline):
    model = Uyelik
    extra = 0
    fk_name = 'kullanici'


class UserAdmin(VarsayilanUserAdmin):
    inlines = [ProfilInline, UyelikInline]
    list_display = ('username', 'email', 'first_name', 'last_name', 'is_staff')
    list_select_related = ('profil',)


@admin.register(Topluluk)
class ToplulukAdmin(admin.ModelAdmin):
    list_display = ('ad', 'davet_kodu', 'olusturma_tarihi')
    search_fields = ('ad',)
    readonly_fields = ('davet_kodu',)


@admin.register(Uyelik)
class UyelikAdmin(admin.ModelAdmin):
    list_display = ('kullanici', 'topluluk', 'rol', 'katilma_tarihi')
    list_filter = ('topluluk', 'rol')
    list_select_related = ('kullanici', 'topluluk')


class KarakterInline(admin.TabularInline):
    model = Karakter
    extra = 1


class SenaryoSurumInline(admin.TabularInline):
    model = SenaryoSurum
    extra = 0
    fields = ('versiyon', 'degisiklik_notu', 'olusturan', 'olusturma_tarihi')
    readonly_fields = ('olusturma_tarihi',)


@admin.register(Senaryo)
class SenaryoAdmin(admin.ModelAdmin):
    list_display = ('baslik', 'topluluk', 'versiyon', 'yukleyen', 'guncelleme_tarihi')
    list_filter = ('topluluk',)
    list_select_related = ('topluluk', 'yukleyen')
    search_fields = ('baslik', 'ozet')
    inlines = [KarakterInline, SenaryoSurumInline]


@admin.register(SenaryoSurum)
class SenaryoSurumAdmin(admin.ModelAdmin):
    list_display = ('senaryo', 'versiyon', 'olusturan', 'olusturma_tarihi')
    list_filter = ('senaryo',)
    list_select_related = ('senaryo', 'olusturan')


class YoklamaInline(admin.TabularInline):
    model = Yoklama
    extra = 0


@admin.register(Prova)
class ProvaAdmin(admin.ModelAdmin):
    list_display = ('baslik', 'topluluk', 'tarih', 'saat', 'bitis_saati', 'yer', 'olusturan')
    list_filter = ('topluluk', 'tarih')
    list_select_related = ('topluluk', 'olusturan')
    filter_horizontal = ('katilimcilar',)
    date_hierarchy = 'tarih'
    inlines = [YoklamaInline]


class KarakterNotuInline(admin.TabularInline):
    model = KarakterNotu
    extra = 0


@admin.register(Karakter)
class KarakterAdmin(admin.ModelAdmin):
    list_display = ('ad', 'grup', 'senaryo', 'oyuncu')
    list_filter = ('senaryo', 'grup')
    list_select_related = ('senaryo', 'oyuncu')
    search_fields = ('ad', 'grup')
    inlines = [KarakterNotuInline]


@admin.register(KarakterNotu)
class KarakterNotuAdmin(admin.ModelAdmin):
    list_display = ('karakter', 'yazar', 'paylasimli', 'olusturma_tarihi')
    list_filter = ('paylasimli',)
    list_select_related = ('karakter', 'yazar')


@admin.register(Duyuru)
class DuyuruAdmin(admin.ModelAdmin):
    list_display = ('baslik', 'topluluk', 'yayinlayan', 'olusturma_tarihi')
    list_filter = ('topluluk',)
    list_select_related = ('topluluk', 'yayinlayan')


@admin.register(Gorev)
class GorevAdmin(admin.ModelAdmin):
    list_display = ('baslik', 'topluluk', 'kategori', 'durum', 'atanan', 'son_tarih')
    list_filter = ('topluluk', 'kategori', 'durum')
    list_select_related = ('topluluk', 'atanan')


@admin.register(Mesaj)
class MesajAdmin(admin.ModelAdmin):
    list_display = ('yazar', 'topluluk', 'olusturma_tarihi')
    list_filter = ('topluluk',)
    search_fields = ('metin', 'yazar__username')


@admin.register(BildirimAboneligi)
class BildirimAboneligiAdmin(admin.ModelAdmin):
    list_display = ('__str__', 'olusturma_tarihi')
    list_select_related = ('kullanici',)
    search_fields = ('kullanici__username',)
    # Tarayıcı üretir; elle düzenlenmez
    readonly_fields = ('kullanici', 'endpoint', 'p256dh', 'auth', 'olusturma_tarihi')


@admin.register(Hatirlatma)
class HatirlatmaAdmin(admin.ModelAdmin):
    list_display = ('prova', 'kullanici', 'gonderim_tarihi')
    list_select_related = ('prova', 'kullanici')


# Varsayılan User admin'i profil ve üyelik destekli sürümle değiştir
admin.site.unregister(User)
admin.site.register(User, UserAdmin)

# Yönetim paneli girişi de site girişiyle aynı kaba kuvvet kilidini kullanır
admin.site.login_form = YonetimGirisFormu

admin.site.site_header = 'SAHNE ARKASI Yönetim'
admin.site.site_title = 'Sahne Arkası'
admin.site.index_title = 'Kulis Yönetimi'
