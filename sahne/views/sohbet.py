"""Topluluk sohbeti (GR-02)."""
from django.conf import settings
from django.contrib import messages
from django.contrib.auth.models import User
from django.http import JsonResponse
from django.middleware.csrf import get_token
from django.shortcuts import get_object_or_404, redirect, render
from django.template.loader import render_to_string
from django.urls import reverse
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_POST

from .. import bildirim, throttle
from ..forms import MesajFormu
from ..middleware import ziyaretci_mi
from ..models import Uyelik
from ._yetki import topluluk_gerekli

GOSTERILEN_MESAJ = 50
BILDIRIM_UZUNLUK = 120


def _mesajlar(request):
    return request.topluluk.mesajlar.select_related('yazar__profil')


def _okundu(request, son_pk):
    """Okundu işaretini yalnızca ileri taşır (eski bir sekme geri götüremez). Ziyaretçi hiçbir şey yazmaz."""
    uyelik = request.uyelik
    if son_pk > uyelik.son_okunan_mesaj and not ziyaretci_mi(request.user):
        Uyelik.objects.filter(pk=uyelik.pk, son_okunan_mesaj__lt=son_pk).update(son_okunan_mesaj=son_pk)
        uyelik.son_okunan_mesaj = son_pk   # bu sayfanın rozeti de güncel olsun


def _bildir(request, mesaj):
    """Diğer üyelerin cihazlarına: "Ad: mesajın başı" (kilit ekranında görünür, gizlilik sayfasında yazılı)."""
    if not bildirim.etkin():
        return
    metin = ' '.join(mesaj.metin.split())
    if len(metin) > BILDIRIM_UZUNLUK:
        metin = metin[:BILDIRIM_UZUNLUK].rstrip() + '…'
    bildirim.arka_planda(
        # Liste burada çekilir: arka plan iş parçacığı yalnızca gönderir
        list(User.objects.filter(uyelikler__topluluk=request.topluluk).exclude(pk=request.user.pk)),
        f'{request.topluluk.ad} · Sohbet', f'{request.user.profil.goruntulenecek_ad}: {metin}',
        reverse('sahne:sohbet'), etiket=f'sohbet-{request.topluluk.pk}',
    )


@topluluk_gerekli
def sohbet(request):
    form = MesajFormu()
    if request.method == 'POST':
        form = MesajFormu(request.POST)
        if throttle.kilitli_mi('sohbet', request.user.pk, maks=settings.SA_SOHBET_MAKS_DAKIKADA):
            form.add_error(None, 'Çok hızlı yazıyorsun; bir dakika sonra tekrar dene.')
        elif form.is_valid():
            throttle.hata_kaydet('sohbet', request.user.pk, sure=60)
            mesaj = form.save(commit=False)
            mesaj.topluluk = request.topluluk
            mesaj.yazar = request.user
            mesaj.save()
            _bildir(request, mesaj)
            return redirect(reverse('sahne:sohbet') + '#mesaj-yaz')
    mesajlar = list(_mesajlar(request).order_by('-pk')[:GOSTERILEN_MESAJ])[::-1]
    son_id = mesajlar[-1].pk if mesajlar else 0
    _okundu(request, son_id)
    return render(request, 'sahne/sohbet.html', {'form': form, 'mesajlar': mesajlar, 'son_id': son_id})


@never_cache
@topluluk_gerekli
def sohbet_yeni(request):
    """Sayfadaki son mesajdan sonrakiler; açık sohbet sayfası bunu birkaç saniyede bir yoklar."""
    try:
        sonra = max(0, min(int(request.GET.get('sonra', 0)), 2**62))
    except ValueError:
        sonra = 0
    mesajlar = list(_mesajlar(request).filter(pk__gt=sonra)[:GOSTERILEN_MESAJ])
    if not mesajlar:
        return JsonResponse({'html': '', 'son': sonra})
    _okundu(request, mesajlar[-1].pk)   # yoklama yalnızca sohbet sayfası açık ve görünürken çalışır
    # Bağlam işlemcileri her yoklamada çalışmasın diye şablona gereken değerler elle verilir
    html = render_to_string('sahne/_mesajlar.html', {
        'mesajlar': mesajlar, 'user': request.user,
        'yonetmen': request.uyelik.yonetmen_mi, 'csrf_token': get_token(request),
    })
    return JsonResponse({'html': html, 'son': mesajlar[-1].pk})


@topluluk_gerekli
@require_POST
def mesaj_sil(request, pk):
    # shortcut: diğer açık sekmelerde silinen mesaj sayfa yenilenene dek görünür; gerekirse yoklamaya silinenleri ekle
    mesaj = get_object_or_404(request.topluluk.mesajlar, pk=pk)
    if mesaj.yazar_id == request.user.pk or request.uyelik.yonetmen_mi:
        mesaj.delete()
    else:
        messages.error(request, 'Yalnızca kendi mesajını silebilirsin.')
    return redirect('sahne:sohbet')
