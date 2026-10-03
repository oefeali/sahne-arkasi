"""Duyurular."""
from django.contrib import messages
from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse

from ..forms import DuyuruFormu
from ..models import Duyuru
from ._yetki import topluluk_gerekli, yonetmen_gerekli


@topluluk_gerekli
def duyuru_listesi(request):
    duyurular = Duyuru.objects.filter(topluluk=request.topluluk).select_related(
        'yayinlayan__profil'
    )
    sayfa = Paginator(duyurular, 10).get_page(request.GET.get('sayfa'))
    return render(request, 'sahne/duyuru_listesi.html', {'sayfa': sayfa})


@yonetmen_gerekli
def duyuru_olustur(request):
    if request.method == 'POST':
        form = DuyuruFormu(request.POST)
        if form.is_valid():
            duyuru = form.save(commit=False)
            duyuru.topluluk = request.topluluk
            duyuru.yayinlayan = request.user
            duyuru.save()
            messages.success(request, 'Duyuru yayınlandı.')
            return redirect('sahne:duyuru_listesi')
    else:
        form = DuyuruFormu()
    return render(request, 'sahne/genel_form.html', {
        'form': form, 'baslik': 'Yeni Duyuru', 'ust_etiket': 'Duyurular',
        'geri_url': reverse('sahne:duyuru_listesi'),
    })


@yonetmen_gerekli
def duyuru_duzenle(request, pk):
    duyuru = get_object_or_404(Duyuru, pk=pk, topluluk=request.topluluk)
    if request.method == 'POST':
        form = DuyuruFormu(request.POST, instance=duyuru)
        if form.is_valid():
            form.save()
            messages.success(request, 'Duyuru güncellendi.')
            return redirect('sahne:duyuru_listesi')
    else:
        form = DuyuruFormu(instance=duyuru)
    return render(request, 'sahne/genel_form.html', {
        'form': form, 'baslik': 'Duyuruyu Düzenle', 'ust_etiket': 'Duyurular',
        'geri_url': reverse('sahne:duyuru_listesi'),
    })


@yonetmen_gerekli
def duyuru_sil(request, pk):
    duyuru = get_object_or_404(Duyuru, pk=pk, topluluk=request.topluluk)
    if request.method == 'POST':
        duyuru.delete()
        messages.success(request, 'Duyuru silindi.')
        return redirect('sahne:duyuru_listesi')
    return render(request, 'sahne/onay.html', {
        'baslik': 'Duyuru silinsin mi?',
        'mesaj': f'“{duyuru.baslik}” kalıcı olarak silinecek.',
        'geri_url': reverse('sahne:duyuru_listesi'),
        'buton': 'Evet, Sil',
        'tehlikeli': True,
    })
