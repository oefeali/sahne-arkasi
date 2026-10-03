"""Panel (dashboard)."""
from django.db.models import Prefetch
from django.shortcuts import render
from django.utils import timezone

from ..models import Duyuru, Gorev, Karakter, Uyelik, Yoklama
from ._yetki import gorunen_provalar, topluluk_gerekli, topluluk_karakterleri


@topluluk_gerekli
def dashboard(request):
    bugun = timezone.localdate()
    topluluk = request.topluluk
    yonetmen = request.uyelik.yonetmen_mi

    gelecek = (
        gorunen_provalar(request)
        .filter(tarih__gte=bugun)
        .select_related('senaryo')
        .prefetch_related(Prefetch(
            'yoklamalar',
            queryset=Yoklama.objects.filter(kullanici=request.user),
            to_attr='benim_yoklamam',
        ))
        .order_by('tarih', 'saat')
    )
    gecmis_sayi = gorunen_provalar(request).filter(tarih__lt=bugun).count()

    baglam = {
        'gelecek_provalar': gelecek[:5],
        'gelecek_prova_sayisi': gelecek.count(),
        'gecmis_prova_sayisi': gecmis_sayi,
        'senaryo_sayisi': topluluk.senaryolar.count(),
        'karakter_sayisi': topluluk_karakterleri(request).count(),
        'uye_sayisi': topluluk.uyelikler.count(),
        'oyuncu_sayisi': topluluk.uyelikler.filter(rol=Uyelik.OYUNCU).count(),
        'son_duyurular': Duyuru.objects.filter(topluluk=topluluk)
        .select_related('yayinlayan__profil')[:3],
        'benim_gorevlerim': Gorev.objects.filter(
            topluluk=topluluk, atanan=request.user
        ).exclude(durum=Gorev.TAMAM)[:5],
        'benim_karakterlerim': Karakter.objects.filter(
            senaryo__topluluk=topluluk, oyuncu=request.user
        ).select_related('senaryo'),
    }
    if not yonetmen:
        # Henüz yanıt vermediğim yaklaşan provalar
        baglam['bekleyen_yoklama_sayisi'] = gelecek.exclude(
            yoklamalar__kullanici=request.user
        ).count()
    return render(request, 'sahne/dashboard.html', baglam)
