"""Teknik ekip görev panosu (yapılacak → devam ediyor → tamamlandı)."""
from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_POST

from ..forms import GorevFormu
from ..models import Gorev
from ._yetki import guvenli_yonlendirme, topluluk_gerekli, yonetmen_gerekli


@topluluk_gerekli
def gorev_panosu(request):
    gorevler = request.topluluk.gorevler.select_related('atanan__profil', 'senaryo')

    kategori = request.GET.get('kategori', '')
    if kategori in dict(Gorev.KATEGORI_SECENEKLERI):
        gorevler = gorevler.filter(kategori=kategori)
    else:
        kategori = ''
    benim = request.GET.get('benim') == '1'
    if benim:
        gorevler = gorevler.filter(atanan=request.user)

    gorevler = list(gorevler)
    kolonlar = [
        {'kod': kod, 'ad': ad, 'gorevler': [g for g in gorevler if g.durum == kod]}
        for kod, ad in Gorev.DURUM_SECENEKLERI
    ]
    return render(request, 'sahne/gorev_panosu.html', {
        'kolonlar': kolonlar,
        'kategoriler': Gorev.KATEGORI_SECENEKLERI,
        'kategori': kategori,
        'benim': benim,
        'durumlar': Gorev.DURUM_SECENEKLERI,
        'toplam': len(gorevler),
    })


@yonetmen_gerekli
def gorev_olustur(request):
    if request.method == 'POST':
        form = GorevFormu(request.POST, topluluk=request.topluluk)
        if form.is_valid():
            gorev = form.save(commit=False)
            gorev.topluluk = request.topluluk
            gorev.olusturan = request.user
            gorev.save()
            messages.success(request, 'Görev eklendi.')
            return redirect('sahne:gorev_panosu')
    else:
        form = GorevFormu(topluluk=request.topluluk)
    return render(request, 'sahne/genel_form.html', {
        'form': form, 'baslik': 'Yeni Görev', 'ust_etiket': 'Görev Panosu',
        'geri_url': reverse('sahne:gorev_panosu'),
    })


@yonetmen_gerekli
def gorev_duzenle(request, pk):
    gorev = get_object_or_404(request.topluluk.gorevler, pk=pk)
    if request.method == 'POST':
        form = GorevFormu(request.POST, instance=gorev, topluluk=request.topluluk)
        if form.is_valid():
            form.save()
            messages.success(request, 'Görev güncellendi.')
            return redirect('sahne:gorev_panosu')
    else:
        form = GorevFormu(instance=gorev, topluluk=request.topluluk)
    return render(request, 'sahne/genel_form.html', {
        'form': form, 'baslik': 'Görevi Düzenle', 'ust_etiket': 'Görev Panosu',
        'geri_url': reverse('sahne:gorev_panosu'),
    })


@yonetmen_gerekli
def gorev_sil(request, pk):
    gorev = get_object_or_404(request.topluluk.gorevler, pk=pk)
    if request.method == 'POST':
        gorev.delete()
        messages.success(request, 'Görev silindi.')
        return redirect('sahne:gorev_panosu')
    return render(request, 'sahne/onay.html', {
        'baslik': 'Görev silinsin mi?',
        'mesaj': f'“{gorev.baslik}” kalıcı olarak silinecek.',
        'geri_url': reverse('sahne:gorev_panosu'),
        'buton': 'Evet, Sil',
        'tehlikeli': True,
    })


@topluluk_gerekli
@require_POST
def gorev_durum(request, pk):
    """Görevin durumunu değiştirir: yönetmen veya görevin sorumlusu yapabilir."""
    gorev = get_object_or_404(request.topluluk.gorevler, pk=pk)
    if not (request.uyelik.yonetmen_mi or gorev.atanan_id == request.user.pk):
        messages.error(request, 'Bu görevin durumunu yalnızca sorumlusu veya yönetmen değiştirebilir.')
    else:
        durum = request.POST.get('durum')
        if durum in dict(Gorev.DURUM_SECENEKLERI):
            gorev.durum = durum
            gorev.save(update_fields=['durum', 'guncelleme_tarihi'])
        else:
            messages.error(request, 'Geçersiz durum.')
    return guvenli_yonlendirme(request, request.POST.get('next'), 'sahne:gorev_panosu')
