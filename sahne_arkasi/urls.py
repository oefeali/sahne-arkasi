"""SAHNE ARKASI — kök URL yapılandırması."""
from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path('yonetim/', admin.site.urls),
    path('', include('sahne.urls')),
]

# NOT: MEDIA_URL bilerek yayınlanmaz. Yüklenen senaryo dosyaları herkese açık
# değildir; yalnızca yetki denetimli görünümler üzerinden indirilir.

handler404 = 'sahne.views.sayfalar.hata_404'
handler500 = 'sahne.views.sayfalar.hata_500'
