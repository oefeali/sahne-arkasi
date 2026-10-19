"""
Şablon bağlam işlemcileri.

- ``topluluk``   : etkin topluluk, üyelik ve rol bilgisi (navbar, yetki kontrolleri)
- ``bildirimler``: önümüzdeki 3 gün içindeki provalar (zil rozeti + hatırlatma modalı)
- ``site``       : site adı, iletişim bilgileri ve Web Push açık anahtarı
"""
from datetime import timedelta

from django.conf import settings
from django.utils import timezone

from .bildirim import etkin as bildirim_etkin
from .middleware import ziyaretci_mi
from .models import Prova

HATIRLATMA_GUN = 3


def topluluk(request):
    uyelik = getattr(request, 'uyelik', None)
    return {
        'aktif_topluluk': getattr(request, 'topluluk', None),
        'uyelik': uyelik,
        'uyelikler': getattr(request, 'uyelikler', []),
        'yonetmen': bool(uyelik and uyelik.yonetmen_mi),
    }


def bildirimler(request):
    kullanici = getattr(request, 'user', None)
    aktif = getattr(request, 'topluluk', None)
    if kullanici is None or not kullanici.is_authenticated or aktif is None:
        return {}

    bugun = timezone.localdate()
    provalar = Prova.objects.filter(
        topluluk=aktif,
        tarih__range=(bugun, bugun + timedelta(days=HATIRLATMA_GUN)),
    )
    # Yönetmen tüm provaları, diğer üyeler yalnızca atandıklarını görür
    if not request.uyelik.yonetmen_mi:
        provalar = provalar.filter(katilimcilar=kullanici)

    yaklasan = [p for p in provalar.order_by('tarih', 'saat') if not p.gecti_mi]
    # Sohbette başkalarının, son okunandan sonra yazdıkları (ziyaretçi salt okur: rozet yok)
    okunmamis = 0 if ziyaretci_mi(kullanici) else aktif.mesajlar.filter(
        pk__gt=request.uyelik.son_okunan_mesaj
    ).exclude(yazar=kullanici).count()
    return {
        'okunmamis_mesaj': okunmamis,
        'yaklasan_provalar': yaklasan,
        'yaklasan_prova_sayisi': len(yaklasan),
        # Tarayıcı bildirimleri için (şablonda `json_script` ile güvenle gömülür)
        'yaklasan_veri': [
            {
                'id': p.pk,
                'baslik': p.baslik,
                'baslangic': p.baslangic.isoformat(),
                'yer': p.yer,
                'url': p.get_absolute_url(),
            }
            for p in yaklasan
        ],
    }


def site(request):
    return {
        'ZIYARETCI_MODU': settings.SA_ZIYARETCI_MODU,
        'GECICI_VERI': settings.SA_GECICI_VERI,
        'ziyaretci': ziyaretci_mi(getattr(request, 'user', None)),
        'SITE_ADI': settings.SITE_ADI,
        'SITE_ILETISIM_EPOSTA': settings.SITE_ILETISIM_EPOSTA,
        'SITE_SORUMLU': settings.SITE_SORUMLU,
        'SITE_GITHUB_URL': settings.SITE_GITHUB_URL,
        'VAPID_ACIK': settings.SA_VAPID_ACIK if bildirim_etkin() else '',
    }
