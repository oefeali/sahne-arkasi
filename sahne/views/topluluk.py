"""Topluluk kurma, katılma, üye ve rol yönetimi."""
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_POST

from .. import throttle
from ..forms import ToplulukFormu, ToplulukKatilFormu
from ..middleware import OTURUM_ANAHTARI
from ..models import Topluluk, Uyelik
from ._yetki import guvenli_yonlendirme, topluluk_gerekli, yonetmen_gerekli

# Davet kodu tahminini zorlaştırmak için kullanıcı başına deneme sınırı
KATIL_MAKS_DENEME = 8
KATIL_KILIT_SANIYE = 900


def _etkinlestir(request, topluluk):
    request.session[OTURUM_ANAHTARI] = topluluk.pk


@login_required
def topluluk_baslangic(request, kod=None):
    """Yeni topluluk kur veya davet koduyla mevcut bir topluluğa katıl."""
    kur_formu = ToplulukFormu(prefix='kur')
    katil_formu = ToplulukKatilFormu(prefix='katil', initial={'kod': kod} if kod else None)

    if request.method == 'POST':
        islem = request.POST.get('islem')
        if islem == 'kur':
            kur_formu = ToplulukFormu(request.POST, prefix='kur')
            if kur_formu.is_valid():
                with transaction.atomic():
                    topluluk = kur_formu.save()
                    Uyelik.objects.create(
                        kullanici=request.user, topluluk=topluluk, rol=Uyelik.YONETMEN
                    )
                _etkinlestir(request, topluluk)
                messages.success(
                    request, f'“{topluluk.ad}” topluluğu kuruldu. Sahne senin, yönetmen!'
                )
                return redirect('sahne:topluluk_ayarlar')
        elif islem == 'katil':
            katil_formu = ToplulukKatilFormu(request.POST, prefix='katil')
            if katil_formu.is_valid():
                if throttle.kilitli_mi('katil', request.user.pk, maks=KATIL_MAKS_DENEME):
                    katil_formu.add_error(
                        'kod', 'Çok fazla hatalı deneme. Lütfen biraz sonra tekrar deneyin.'
                    )
                else:
                    topluluk = Topluluk.objects.filter(
                        davet_kodu=katil_formu.cleaned_data['kod']
                    ).first()
                    if topluluk is None:
                        throttle.hata_kaydet(
                            'katil', request.user.pk, sure=KATIL_KILIT_SANIYE
                        )
                        katil_formu.add_error('kod', 'Geçersiz davet kodu.')
                    else:
                        _, yeni = Uyelik.objects.get_or_create(
                            kullanici=request.user, topluluk=topluluk,
                            defaults={'rol': Uyelik.OYUNCU},
                        )
                        throttle.sifirla('katil', request.user.pk)
                        _etkinlestir(request, topluluk)
                        messages.success(
                            request,
                            f'“{topluluk.ad}” topluluğuna katıldın!' if yeni
                            else f'Zaten “{topluluk.ad}” topluluğunun üyesisin.',
                        )
                        return redirect('sahne:dashboard')

    return render(request, 'sahne/topluluk_baslangic.html', {
        'kur_formu': kur_formu, 'katil_formu': katil_formu,
    })


@login_required
@require_POST
def topluluk_degistir(request):
    """Etkin topluluğu değiştirir (yalnızca üyesi olunan topluluklar)."""
    try:
        hedef = int(request.POST.get('topluluk', ''))
    except ValueError:
        hedef = None
    uyelik = next((u for u in request.uyelikler if u.topluluk_id == hedef), None)
    if uyelik is None:
        messages.error(request, 'Bu topluluğun üyesi değilsiniz.')
    else:
        _etkinlestir(request, uyelik.topluluk)
        messages.info(request, f'Etkin topluluk: {uyelik.topluluk.ad}')
    return guvenli_yonlendirme(request, request.POST.get('next'), 'sahne:dashboard')


@topluluk_gerekli
def topluluk_ayarlar(request):
    topluluk = request.topluluk
    yonetmen = request.uyelik.yonetmen_mi
    form = None

    if yonetmen:
        if request.method == 'POST':
            form = ToplulukFormu(request.POST, instance=topluluk)
            if form.is_valid():
                form.save()
                messages.success(request, 'Topluluk bilgileri güncellendi.')
                return redirect('sahne:topluluk_ayarlar')
        else:
            form = ToplulukFormu(instance=topluluk)
    elif request.method == 'POST':
        messages.error(request, 'Bu işlem için Yönetmen yetkisi gereklidir.')
        return redirect('sahne:topluluk_ayarlar')

    uyelikler = topluluk.uyelikler.select_related('kullanici__profil').order_by(
        'rol', 'kullanici__first_name', 'kullanici__username'
    )
    davet_adresi = request.build_absolute_uri(
        reverse('sahne:topluluga_katil', args=[topluluk.davet_kodu])
    )
    return render(request, 'sahne/topluluk_ayarlar.html', {
        'form': form,
        'uyelikler': uyelikler,
        'davet_adresi': davet_adresi,
        'rol_secenekleri': Uyelik.ROL_SECENEKLERI,
    })


@yonetmen_gerekli
@require_POST
def davet_yenile(request):
    request.topluluk.davet_kodunu_yenile()
    messages.success(
        request, 'Yeni davet kodu oluşturuldu. Eski kodla artık katılım yapılamaz.'
    )
    return redirect('sahne:topluluk_ayarlar')


@yonetmen_gerekli
@require_POST
def uye_rol(request, pk):
    uyelik = get_object_or_404(request.topluluk.uyelikler, pk=pk)
    rol = request.POST.get('rol')
    if rol not in dict(Uyelik.ROL_SECENEKLERI):
        messages.error(request, 'Geçersiz rol.')
    elif (
        uyelik.rol == Uyelik.YONETMEN and rol != Uyelik.YONETMEN
        and request.topluluk.yonetmen_sayisi <= 1
    ):
        messages.error(request, 'Topluluğun son yönetmeninin rolü değiştirilemez.')
    else:
        uyelik.rol = rol
        uyelik.save(update_fields=['rol'])
        messages.success(
            request, f'{uyelik.kullanici.profil.goruntulenecek_ad}: {uyelik.get_rol_display()}'
        )
    return redirect('sahne:topluluk_ayarlar')


@yonetmen_gerekli
@require_POST
def uye_cikar(request, pk):
    uyelik = get_object_or_404(request.topluluk.uyelikler, pk=pk)
    if uyelik.kullanici_id == request.user.pk:
        messages.error(request, 'Kendinizi buradan çıkaramazsınız; “Topluluktan ayrıl”ı kullanın.')
    else:
        ad = uyelik.kullanici.profil.goruntulenecek_ad
        uyelik.delete()
        messages.success(request, f'{ad} topluluktan çıkarıldı.')
    return redirect('sahne:topluluk_ayarlar')


@topluluk_gerekli
@require_POST
def topluluk_ayril(request):
    uyelik = request.uyelik
    topluluk = request.topluluk
    if (
        uyelik.yonetmen_mi and topluluk.yonetmen_sayisi == 1
        and topluluk.uyelikler.count() > 1
    ):
        messages.error(
            request, 'Ayrılmadan önce başka bir üyeyi yönetmen olarak atamalısınız.'
        )
        return redirect('sahne:topluluk_ayarlar')

    ad = topluluk.ad
    uyelik.delete()
    if not topluluk.uyelikler.exists():
        topluluk.delete()  # son üye ayrıldı: topluluk ve içeriği silinir
    request.session.pop(OTURUM_ANAHTARI, None)
    messages.info(request, f'“{ad}” topluluğundan ayrıldınız.')
    return redirect('sahne:dashboard')
