"""SAHNE ARKASI — uygulama URL'leri."""
from django.contrib.auth import views as auth_views
from django.urls import path, reverse_lazy

from .forms import ParolaDegistirFormu, YeniParolaFormu
from .views import (
    bildirim,
    duyuru,
    gorev,
    hesap,
    karakter,
    panel,
    prova,
    sayfalar,
    senaryo,
    sohbet,
    topluluk,
    zamanlayici,
)

app_name = 'sahne'

urlpatterns = [
    # Genel
    path('', hesap.anasayfa, name='anasayfa'),
    path('panel/', panel.dashboard, name='dashboard'),
    path('gizlilik/', sayfalar.gizlilik, name='gizlilik'),
    path('hakkinda/', sayfalar.hakkinda, name='hakkinda'),
    path('saglik/', sayfalar.saglik, name='saglik'),
    path('zamanlayici/hatirlat/', zamanlayici.hatirlat, name='zamanlayici_hatirlat'),

    # Uygulama (PWA): bildirim ve servis çalışanı kökte olmalı
    path('manifest.webmanifest', sayfalar.manifest, name='manifest'),
    path('sw.js', sayfalar.servis_calisani, name='servis_calisani'),
    path('cevrimdisi/', sayfalar.cevrimdisi, name='cevrimdisi'),
    path('.well-known/assetlinks.json', sayfalar.android_baglantilari, name='android_baglantilari'),

    # Topluluk sohbeti
    path('sohbet/', sohbet.sohbet, name='sohbet'),
    path('sohbet/yeni/', sohbet.sohbet_yeni, name='sohbet_yeni'),
    path('sohbet/<int:pk>/sil/', sohbet.mesaj_sil, name='mesaj_sil'),

    # Web Push: bu cihazda bildirimleri aç / kapat
    path('bildirim/abone/', bildirim.abone, name='bildirim_abone'),
    path('bildirim/birak/', bildirim.birak, name='bildirim_birak'),

    # Hesap
    path('giris/', hesap.GirisGorunumu.as_view(), name='giris'),
    path('cikis/', auth_views.LogoutView.as_view(), name='cikis'),  # yalnızca POST
    path('kayit/', hesap.kayit, name='kayit'),
    path('ziyaretci/', hesap.ziyaretci_girisi, name='ziyaretci_girisi'),
    path('profil/', hesap.profil, name='profil'),
    path('profil/takvim-anahtari/', hesap.takvim_anahtari_yenile, name='takvim_anahtari_yenile'),
    path('profil/sil/', hesap.hesap_sil, name='hesap_sil'),

    # Parola işlemleri
    path('parola/sifirla/', hesap.ParolaSifirlaGorunumu.as_view(), name='parola_sifirla'),
    path('parola/sifirla/gonderildi/', auth_views.PasswordResetDoneView.as_view(
        template_name='sahne/parola_sifirla_gonderildi.html'), name='parola_sifirla_gonderildi'),
    path('parola/sifirla/<uidb64>/<token>/', auth_views.PasswordResetConfirmView.as_view(
        template_name='sahne/parola_sifirla_onay.html', form_class=YeniParolaFormu,
        success_url=reverse_lazy('sahne:parola_sifirla_bitti')), name='parola_sifirla_onay'),
    path('parola/sifirla/bitti/', auth_views.PasswordResetCompleteView.as_view(
        template_name='sahne/parola_sifirla_bitti.html'), name='parola_sifirla_bitti'),
    path('parola/degistir/', auth_views.PasswordChangeView.as_view(
        template_name='sahne/parola_degistir.html', form_class=ParolaDegistirFormu,
        success_url=reverse_lazy('sahne:profil')), name='parola_degistir'),

    # Topluluk
    path('topluluk/baslangic/', topluluk.topluluk_baslangic, name='topluluk_baslangic'),
    path('katil/<str:kod>/', topluluk.topluluk_baslangic, name='topluluga_katil'),
    path('topluluk/degistir/', topluluk.topluluk_degistir, name='topluluk_degistir'),
    path('topluluk/', topluluk.topluluk_ayarlar, name='topluluk_ayarlar'),
    path('topluluk/davet-yenile/', topluluk.davet_yenile, name='davet_yenile'),
    path('topluluk/ayril/', topluluk.topluluk_ayril, name='topluluk_ayril'),
    path('topluluk/uyeler/<int:pk>/rol/', topluluk.uye_rol, name='uye_rol'),
    path('topluluk/uyeler/<int:pk>/cikar/', topluluk.uye_cikar, name='uye_cikar'),

    # Prova takvimi
    path('takvim/', prova.prova_takvim, name='prova_takvim'),
    path('takvim/ical/<str:anahtar>.ics', prova.takvim_ical, name='takvim_ical'),
    path('provalar/', prova.prova_listesi, name='prova_listesi'),
    path('provalar/yeni/', prova.prova_olustur, name='prova_olustur'),
    path('provalar/<int:pk>/', prova.prova_detay, name='prova_detay'),
    path('provalar/<int:pk>/duzenle/', prova.prova_duzenle, name='prova_duzenle'),
    path('provalar/<int:pk>/sil/', prova.prova_sil, name='prova_sil'),
    path('provalar/<int:pk>/yoklama/', prova.yoklama_ver, name='yoklama_ver'),

    # Senaryolar
    path('senaryolar/', senaryo.senaryo_listesi, name='senaryo_listesi'),
    path('senaryolar/yeni/', senaryo.senaryo_olustur, name='senaryo_olustur'),
    path('senaryolar/<int:pk>/', senaryo.senaryo_detay, name='senaryo_detay'),
    path('senaryolar/<int:pk>/duzenle/', senaryo.senaryo_duzenle, name='senaryo_duzenle'),
    path('senaryolar/<int:pk>/sil/', senaryo.senaryo_sil, name='senaryo_sil'),
    path('senaryolar/<int:pk>/dosya/', senaryo.senaryo_dosya, name='senaryo_dosya'),
    path('senaryolar/<int:pk>/repliklerim/', senaryo.senaryo_repliklerim, name='senaryo_repliklerim'),
    path('senaryolar/<int:pk>/surumler/', senaryo.senaryo_surumler, name='senaryo_surumler'),
    path('senaryolar/<int:pk>/surumler/<int:surum_pk>/dosya/', senaryo.senaryo_surum_dosya,
         name='senaryo_surum_dosya'),
    path('senaryolar/<int:pk>/surumler/<int:surum_pk>/geri-yukle/',
         senaryo.senaryo_surum_geri_yukle, name='senaryo_surum_geri_yukle'),
    path('senaryolar/<int:pk>/diff/<int:eski_pk>/<int:yeni_pk>/', senaryo.senaryo_diff,
         name='senaryo_diff'),

    # Karakter ağacı
    path('karakterler/', karakter.karakter_agaci, name='karakter_agaci'),
    path('karakterler/yeni/', karakter.karakter_olustur, name='karakter_olustur'),
    path('karakterler/<int:pk>/', karakter.karakter_detay, name='karakter_detay'),
    path('karakterler/<int:pk>/duzenle/', karakter.karakter_duzenle, name='karakter_duzenle'),
    path('karakterler/<int:pk>/sil/', karakter.karakter_sil, name='karakter_sil'),
    path('karakterler/<int:pk>/not-ekle/', karakter.not_ekle, name='not_ekle'),
    path('notlar/<int:pk>/duzenle/', karakter.not_duzenle, name='not_duzenle'),
    path('notlar/<int:pk>/sil/', karakter.not_sil, name='not_sil'),

    # Duyurular
    path('duyurular/', duyuru.duyuru_listesi, name='duyuru_listesi'),
    path('duyurular/yeni/', duyuru.duyuru_olustur, name='duyuru_olustur'),
    path('duyurular/<int:pk>/duzenle/', duyuru.duyuru_duzenle, name='duyuru_duzenle'),
    path('duyurular/<int:pk>/sil/', duyuru.duyuru_sil, name='duyuru_sil'),

    # Görev panosu
    path('gorevler/', gorev.gorev_panosu, name='gorev_panosu'),
    path('gorevler/yeni/', gorev.gorev_olustur, name='gorev_olustur'),
    path('gorevler/<int:pk>/duzenle/', gorev.gorev_duzenle, name='gorev_duzenle'),
    path('gorevler/<int:pk>/sil/', gorev.gorev_sil, name='gorev_sil'),
    path('gorevler/<int:pk>/durum/', gorev.gorev_durum, name='gorev_durum'),
]
