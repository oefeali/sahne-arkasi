"""Karakter ağacı, karakterler ve karakter notları."""
from django.contrib import messages
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST

from ..forms import KarakterFormu, KarakterNotuFormu
from ..models import KarakterNotu
from ._yetki import topluluk_gerekli, topluluk_karakterleri, yonetmen_gerekli


@topluluk_gerekli
def karakter_agaci(request):
    """
    Senaryo → Küme (dal) → Karakter hiyerarşisini ağaç görünümünde sunar.

    Karakterler `grup` alanına göre kümelenir. Not sayaçları yalnızca kullanıcının
    görebileceği notları (paylaşımlı + kendi notları) sayar.
    """
    senaryolar = request.topluluk.senaryolar.prefetch_related(
        'karakterler__oyuncu__profil', 'karakterler__notlar',
    )

    agac = []
    for senaryo in senaryolar:
        gruplar = {}
        karakter_sayisi = 0
        for karakter in senaryo.karakterler.all():
            karakter.gorunen_not_sayisi = sum(
                1 for n in karakter.notlar.all()
                if n.paylasimli or n.yazar_id == request.user.pk
            )
            gruplar.setdefault(karakter.grup or 'Diğer', []).append(karakter)
            karakter_sayisi += 1
        # 'Diğer' kümesini sona al
        sirali = sorted(gruplar.items(), key=lambda x: (x[0] == 'Diğer', x[0]))
        agac.append({
            'senaryo': senaryo,
            'dallar': [{'ad': ad, 'karakterler': ks} for ad, ks in sirali],
            'karakter_sayisi': karakter_sayisi,
        })
    return render(request, 'sahne/karakter_agaci.html', {'agac': agac})


@topluluk_gerekli
def karakter_detay(request, pk):
    karakter = get_object_or_404(
        topluluk_karakterleri(request).select_related('senaryo', 'oyuncu__profil'), pk=pk
    )
    # Paylaşımlı notlar topluluğa açık; özel notlar yalnızca yazarına
    notlar = karakter.notlar.select_related('yazar__profil').filter(
        Q(paylasimli=True) | Q(yazar=request.user)
    )
    return render(request, 'sahne/karakter_detay.html', {
        'karakter': karakter,
        'notlar': notlar,
        'not_formu': KarakterNotuFormu(),
    })


@yonetmen_gerekli
def karakter_olustur(request):
    if request.method == 'POST':
        form = KarakterFormu(request.POST, topluluk=request.topluluk)
        if form.is_valid():
            karakter = form.save()
            messages.success(request, f'“{karakter.ad}” karakteri eklendi.')
            return redirect(karakter)
    else:
        form = KarakterFormu(
            topluluk=request.topluluk, initial={'senaryo': request.GET.get('senaryo')}
        )
    return render(request, 'sahne/genel_form.html', {
        'form': form, 'baslik': 'Yeni Karakter Ekle', 'ust_etiket': 'Karakter Ağacı',
        'geri_url': reverse('sahne:karakter_agaci'),
    })


@yonetmen_gerekli
def karakter_duzenle(request, pk):
    karakter = get_object_or_404(topluluk_karakterleri(request), pk=pk)
    ad = karakter.ad
    if request.method == 'POST':
        form = KarakterFormu(request.POST, instance=karakter, topluluk=request.topluluk)
        if form.is_valid():
            form.save()
            messages.success(request, 'Karakter güncellendi.')
            return redirect(karakter)
    else:
        form = KarakterFormu(instance=karakter, topluluk=request.topluluk)
    return render(request, 'sahne/genel_form.html', {
        'form': form, 'baslik': f'Karakteri Düzenle: {ad}', 'ust_etiket': 'Karakter Ağacı',
        'geri_url': karakter.get_absolute_url(),
    })


@yonetmen_gerekli
def karakter_sil(request, pk):
    karakter = get_object_or_404(topluluk_karakterleri(request), pk=pk)
    if request.method == 'POST':
        ad = karakter.ad
        karakter.delete()
        messages.success(request, f'“{ad}” karakteri ve notları silindi.')
        return redirect('sahne:karakter_agaci')
    return render(request, 'sahne/onay.html', {
        'baslik': 'Karakter silinsin mi?',
        'mesaj': f'“{karakter.ad}” ve bu karaktere yazılmış tüm notlar kalıcı olarak silinecek.',
        'geri_url': karakter.get_absolute_url(),
        'buton': 'Evet, Sil',
        'tehlikeli': True,
    })


@topluluk_gerekli
@require_POST
def not_ekle(request, pk):
    karakter = get_object_or_404(topluluk_karakterleri(request), pk=pk)
    form = KarakterNotuFormu(request.POST)
    if form.is_valid():
        notu = form.save(commit=False)
        notu.karakter = karakter
        notu.yazar = request.user
        notu.save()
        messages.success(request, 'Notunuz Karakter Ağacı\'na eklendi.')
    else:
        messages.error(request, 'Not kaydedilemedi: not içeriği boş olamaz.')
    return redirect(karakter)


def _not_getir(request, pk):
    return get_object_or_404(
        KarakterNotu.objects.filter(karakter__senaryo__topluluk=request.topluluk)
        .select_related('karakter'),
        pk=pk,
    )


@topluluk_gerekli
def not_duzenle(request, pk):
    """Bir notu yalnızca yazarı düzenleyebilir."""
    notu = _not_getir(request, pk)
    if notu.yazar_id != request.user.pk:
        messages.error(request, 'Yalnızca kendi notunuzu düzenleyebilirsiniz.')
        return redirect(notu.karakter)
    if request.method == 'POST':
        form = KarakterNotuFormu(request.POST, instance=notu)
        if form.is_valid():
            notu = form.save(commit=False)
            notu.guncelleme_tarihi = timezone.now()
            notu.save()
            messages.success(request, 'Not güncellendi.')
            return redirect(notu.karakter)
    else:
        form = KarakterNotuFormu(instance=notu)
    return render(request, 'sahne/genel_form.html', {
        'form': form, 'baslik': f'Notu Düzenle: {notu.karakter.ad}',
        'ust_etiket': 'Karakter Notu', 'geri_url': notu.karakter.get_absolute_url(),
    })


@topluluk_gerekli
def not_sil(request, pk):
    """Notu yazarı siler; yönetmen ise yalnızca paylaşımlı notları kaldırabilir."""
    notu = _not_getir(request, pk)
    izinli = notu.yazar_id == request.user.pk or (
        request.uyelik.yonetmen_mi and notu.paylasimli
    )
    if not izinli:
        messages.error(request, 'Bu notu silme yetkiniz yok.')
        return redirect(notu.karakter)
    if request.method == 'POST':
        karakter = notu.karakter
        notu.delete()
        messages.success(request, 'Not silindi.')
        return redirect(karakter)
    return render(request, 'sahne/onay.html', {
        'baslik': 'Not silinsin mi?',
        'mesaj': 'Bu not kalıcı olarak silinecek.',
        'geri_url': notu.karakter.get_absolute_url(),
        'buton': 'Evet, Sil',
        'tehlikeli': True,
    })
