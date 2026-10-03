"""Senaryo modülü: metin, dosya, sürüm geçmişi, diff ve replik görünümü."""
import os

from django.contrib import messages
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Count, Q
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse

from ..diff import satir_farki
from ..forms import SenaryoFormu
from ..models import SenaryoSurum
from ..replikler import replikleri_isaretle
from ._yetki import topluluk_gerekli, yonetmen_gerekli


def sonraki_versiyon(versiyon):
    """'2.1' → '2.2', '3' → '4', 'v3-beta' → 'v3-beta.1'."""
    parcalar = (versiyon or '1.0').strip().split('.')
    if parcalar[-1].isdigit():
        parcalar[-1] = str(int(parcalar[-1]) + 1)
        return '.'.join(parcalar)[:20]
    return f'{versiyon.strip()}.1'[:20]


def _surum_kaydet(senaryo, kullanici, not_metni=''):
    """Senaryonun mevcut halini (metin + dosya) sürüm geçmişine ekler."""
    SenaryoSurum.objects.create(
        senaryo=senaryo,
        versiyon=senaryo.versiyon,
        icerik=senaryo.icerik,
        dosya=senaryo.dosya.name if senaryo.dosya else None,
        dosya_adi=senaryo.dosya_adi,
        degisiklik_notu=not_metni,
        olusturan=kullanici,
    )


def _dosya_yaniti(dosya, gorunen_ad):
    """Dosyayı indirme olarak sunar (tarayıcıda çalıştırılmaz)."""
    if not dosya:
        raise Http404('Dosya yok.')
    try:
        acik = dosya.open('rb')
    except (FileNotFoundError, ValueError) as hata:
        raise Http404('Dosya bulunamadı.') from hata
    yanit = FileResponse(
        acik, as_attachment=True, filename=gorunen_ad or os.path.basename(dosya.name)
    )
    yanit['Cache-Control'] = 'private, max-age=300'
    return yanit


@topluluk_gerekli
def senaryo_listesi(request):
    senaryolar = request.topluluk.senaryolar.annotate(
        karakter_sayisi=Count('karakterler', distinct=True)
    ).order_by('-guncelleme_tarihi', '-pk')
    q = request.GET.get('q', '').strip()
    if q:
        senaryolar = senaryolar.filter(Q(baslik__icontains=q) | Q(ozet__icontains=q))
    sayfa = Paginator(senaryolar, 12).get_page(request.GET.get('sayfa'))
    return render(request, 'sahne/senaryo_listesi.html', {'sayfa': sayfa, 'q': q})


@topluluk_gerekli
def senaryo_detay(request, pk):
    senaryo = get_object_or_404(
        request.topluluk.senaryolar.select_related('yukleyen__profil')
        .prefetch_related('karakterler__oyuncu__profil'),
        pk=pk,
    )
    return render(request, 'sahne/senaryo_detay.html', {'senaryo': senaryo})


@yonetmen_gerekli
def senaryo_olustur(request):
    if request.method == 'POST':
        form = SenaryoFormu(request.POST, request.FILES)
        if form.is_valid():
            with transaction.atomic():
                senaryo = form.save(commit=False)
                senaryo.topluluk = request.topluluk
                senaryo.yukleyen = request.user
                senaryo.save()
                _surum_kaydet(
                    senaryo, request.user,
                    form.cleaned_data.get('degisiklik_notu') or 'İlk sürüm',
                )
            messages.success(request, f'“{senaryo.baslik}” senaryosu yüklendi.')
            return redirect(senaryo)
    else:
        form = SenaryoFormu()
    return render(request, 'sahne/genel_form.html', {
        'form': form, 'baslik': 'Yeni Senaryo Yükle', 'ust_etiket': 'Senaryo Modülü',
        'geri_url': reverse('sahne:senaryo_listesi'), 'coklu_parca': True,
    })


@yonetmen_gerekli
def senaryo_duzenle(request, pk):
    senaryo = get_object_or_404(request.topluluk.senaryolar, pk=pk)
    # Form, örneği doğrulama sırasında değiştirdiği için özgün değerler önceden alınır
    baslik = senaryo.baslik
    eski_icerik, eski_versiyon = senaryo.icerik, senaryo.versiyon

    if request.method == 'POST':
        form = SenaryoFormu(request.POST, request.FILES, instance=senaryo)
        if form.is_valid():
            dosya_degisti = 'dosya' in form.changed_data
            icerik_degisti = form.cleaned_data['icerik'] != eski_icerik
            notu = form.cleaned_data.get('degisiklik_notu')
            with transaction.atomic():
                senaryo = form.save(commit=False)
                otomatik_artis = (
                    (icerik_degisti or dosya_degisti) and senaryo.versiyon == eski_versiyon
                )
                if otomatik_artis:
                    senaryo.versiyon = sonraki_versiyon(eski_versiyon)
                senaryo.save()
                if icerik_degisti or dosya_degisti or notu or senaryo.versiyon != eski_versiyon:
                    _surum_kaydet(senaryo, request.user, notu or 'Güncelleme')
            if otomatik_artis:
                messages.success(
                    request, f'Senaryo güncellendi; sürüm otomatik olarak v{senaryo.versiyon} oldu.'
                )
            else:
                messages.success(request, 'Senaryo güncellendi.')
            return redirect(senaryo)
    else:
        form = SenaryoFormu(instance=senaryo)
    return render(request, 'sahne/genel_form.html', {
        'form': form, 'baslik': f'Senaryoyu Düzenle: {baslik}',
        'ust_etiket': 'Senaryo Modülü', 'geri_url': senaryo.get_absolute_url(),
        'coklu_parca': True,
    })


@yonetmen_gerekli
def senaryo_sil(request, pk):
    senaryo = get_object_or_404(request.topluluk.senaryolar, pk=pk)
    if request.method == 'POST':
        baslik = senaryo.baslik
        senaryo.delete()
        messages.success(request, f'“{baslik}” senaryosu ve karakterleri silindi.')
        return redirect('sahne:senaryo_listesi')
    return render(request, 'sahne/onay.html', {
        'baslik': 'Senaryo silinsin mi?',
        'mesaj': f'“{senaryo.baslik}”, tüm sürümleri, karakterleri ve karakter notlarıyla '
                 'birlikte kalıcı olarak silinecek. Bu işlem geri alınamaz.',
        'geri_url': senaryo.get_absolute_url(),
        'buton': 'Evet, Sil',
        'tehlikeli': True,
    })


@topluluk_gerekli
def senaryo_dosya(request, pk):
    senaryo = get_object_or_404(request.topluluk.senaryolar, pk=pk)
    return _dosya_yaniti(senaryo.dosya, senaryo.dosya_adi)


@topluluk_gerekli
def senaryo_surumler(request, pk):
    """Bir senaryonun tüm sürümlerini listeler (en yeni en üstte)."""
    senaryo = get_object_or_404(request.topluluk.senaryolar, pk=pk)
    surumler = list(senaryo.surumler.select_related('olusturan__profil'))
    # Her sürümü bir öncekiyle (daha eski komşu) eşleştir
    satirlar = [
        {'surum': s, 'onceki': surumler[i + 1] if i + 1 < len(surumler) else None}
        for i, s in enumerate(surumler)
    ]
    return render(request, 'sahne/senaryo_surumler.html', {
        'senaryo': senaryo, 'satirlar': satirlar, 'surum_sayisi': len(surumler),
    })


@topluluk_gerekli
def senaryo_surum_dosya(request, pk, surum_pk):
    senaryo = get_object_or_404(request.topluluk.senaryolar, pk=pk)
    surum = get_object_or_404(senaryo.surumler, pk=surum_pk)
    return _dosya_yaniti(surum.dosya, surum.dosya_adi)


@topluluk_gerekli
def senaryo_diff(request, pk, eski_pk, yeni_pk):
    """İki senaryo sürümü arasındaki farkı gösterir (kelime düzeyinde vurgulu)."""
    senaryo = get_object_or_404(request.topluluk.senaryolar, pk=pk)
    eski = get_object_or_404(senaryo.surumler, pk=eski_pk)
    yeni = get_object_or_404(senaryo.surumler, pk=yeni_pk)
    return render(request, 'sahne/senaryo_diff.html', {
        'senaryo': senaryo, 'eski': eski, 'yeni': yeni,
        'fark': satir_farki(eski.icerik, yeni.icerik),
    })


@yonetmen_gerekli
def senaryo_surum_geri_yukle(request, pk, surum_pk):
    """Eski bir sürümün metnini ve dosyasını yeni bir sürüm olarak geri getirir."""
    senaryo = get_object_or_404(request.topluluk.senaryolar, pk=pk)
    surum = get_object_or_404(senaryo.surumler, pk=surum_pk)
    if request.method == 'POST':
        with transaction.atomic():
            senaryo.icerik = surum.icerik
            senaryo.dosya = surum.dosya.name if surum.dosya else None
            senaryo.dosya_adi = surum.dosya_adi
            senaryo.versiyon = sonraki_versiyon(senaryo.versiyon)
            senaryo.save()
            _surum_kaydet(
                senaryo, request.user, f'v{surum.versiyon} sürümüne geri dönüldü'
            )
        messages.success(
            request, f'v{surum.versiyon} geri yüklendi (yeni sürüm: v{senaryo.versiyon}).'
        )
        return redirect(senaryo)
    return render(request, 'sahne/onay.html', {
        'baslik': f'v{surum.versiyon} sürümüne dönülsün mü?',
        'mesaj': 'Güncel metin ve dosya bu sürümle değiştirilir. Mevcut hâl kaybolmaz; '
                 'sürüm geçmişinde kalır ve geri dönüş yeni bir sürüm olarak kaydedilir.',
        'geri_url': reverse('sahne:senaryo_surumler', args=[senaryo.pk]),
        'buton': 'Evet, Geri Yükle',
        'tehlikeli': False,
    })


@topluluk_gerekli
def senaryo_repliklerim(request, pk):
    """
    Oyuncunun kendi repliklerini vurgular (ve isteğe bağlı olarak yalnızca
    onları, tetikleyen önceki replikle birlikte, listeler).
    """
    senaryo = get_object_or_404(
        request.topluluk.senaryolar.prefetch_related('karakterler__oyuncu__profil'), pk=pk
    )
    karakterler = list(senaryo.karakterler.all())

    secili = None
    try:
        secili_id = int(request.GET.get('karakter', ''))
    except ValueError:
        secili_id = None
    if secili_id is not None:
        secili = next((k for k in karakterler if k.pk == secili_id), None)

    if secili is not None:
        adlar = [secili.ad]
    else:
        adlar = [k.ad for k in karakterler if k.oyuncu_id == request.user.pk]

    bloklar = replikleri_isaretle(senaryo.icerik, adlar)
    benimkiler = [b for b in bloklar if b.benim]
    sadece = request.GET.get('sadece') == '1'
    return render(request, 'sahne/senaryo_repliklerim.html', {
        'senaryo': senaryo,
        'karakterler': karakterler,
        'secili': secili,
        'adlar': adlar,
        'bloklar': benimkiler if sadece else bloklar,
        'sadece': sadece,
        'replik_sayisi': len(benimkiler),
        'kelime_sayisi': sum(len(s.split()) for b in benimkiler for s in b.satirlar),
    })
