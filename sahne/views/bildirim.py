"""Web Push aboneliği (GR-02/03 m3): bu cihazda bildirimleri aç / kapat."""
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.views.decorators.http import require_POST

from .. import bildirim
from ..forms import BildirimAbonelikFormu
from ..models import BildirimAboneligi


@login_required
@require_POST
def abone(request):
    if not bildirim.etkin():
        return JsonResponse({'durum': 'kapali'}, status=404)
    form = BildirimAbonelikFormu(request.POST)
    if not form.is_valid():
        return JsonResponse({'durum': 'gecersiz', 'hatalar': form.errors}, status=400)
    veri = form.cleaned_data
    # Paylaşılan cihazda başka hesap bildirim açarsa cihaz artık onundur
    BildirimAboneligi.objects.update_or_create(
        endpoint=veri['endpoint'],
        defaults={'kullanici': request.user, 'p256dh': veri['p256dh'], 'auth': veri['auth']},
    )
    fazla = list(request.user.bildirim_abonelikleri.order_by('-pk').values_list('pk', flat=True)[bildirim.MAKS_CIHAZ:])
    BildirimAboneligi.objects.filter(pk__in=fazla).delete()
    return JsonResponse({'durum': 'ok'})


@login_required
@require_POST
def birak(request):
    request.user.bildirim_abonelikleri.filter(endpoint=request.POST.get('endpoint', '')).delete()
    return JsonResponse({'durum': 'ok'})
