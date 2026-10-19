"""Prova takvimi, yoklama (RSVP) ve iCal aboneliği."""
import calendar as takvim_modulu
from collections import Counter
from datetime import timedelta

from django.contrib import messages
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Q
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from ..forms import ProvaFormu, YoklamaFormu
from ..ical import takvim_uret
from ..models import Profil, Prova, Uyelik, Yoklama
from ._yetki import gorunen_provalar, topluluk_gerekli, yonetmen_gerekli

AY_ADLARI = ['', 'Ocak', 'Şubat', 'Mart', 'Nisan', 'Mayıs', 'Haziran',
             'Temmuz', 'Ağustos', 'Eylül', 'Ekim', 'Kasım', 'Aralık']
MIN_YIL, MAKS_YIL = 1970, 2100


@topluluk_gerekli
def prova_listesi(request):
    bugun = timezone.localdate()
    provalar = gorunen_provalar(request).select_related('senaryo').prefetch_related(
        'katilimcilar__profil'
    )
    gelecek = provalar.filter(tarih__gte=bugun).order_by('tarih', 'saat')
    gecmis = provalar.filter(tarih__lt=bugun).order_by('-tarih', '-saat')
    sayfa = Paginator(gecmis, 15).get_page(request.GET.get('sayfa'))
    return render(request, 'sahne/prova_listesi.html', {
        'gelecek_provalar': gelecek,
        'gecmis_sayfa': sayfa,
    })


@topluluk_gerekli
def prova_takvim(request):
    """Provaları aylık takvim ızgarasında gösterir (önceki/sonraki ay gezinme)."""
    bugun = timezone.localdate()
    try:
        yil = int(request.GET.get('yil', bugun.year))
        ay = int(request.GET.get('ay', bugun.month))
    except (TypeError, ValueError):
        yil, ay = bugun.year, bugun.month
    # Geçersiz/aşırı değerler (ör. ?yil=99999) hataya değil bugüne düşer
    if not (1 <= ay <= 12 and MIN_YIL <= yil <= MAKS_YIL):
        yil, ay = bugun.year, bugun.month

    qs = (
        gorunen_provalar(request)
        .filter(tarih__year=yil, tarih__month=ay)
        .order_by('saat')
    )
    gun_provalari = {}
    for p in qs:
        gun_provalari.setdefault(p.tarih, []).append(p)

    haftalar = []
    for hafta in takvim_modulu.Calendar(firstweekday=0).monthdatescalendar(yil, ay):
        haftalar.append([
            {
                'tarih': g,
                'ay_icinde': g.month == ay,
                'bugun': g == bugun,
                'provalar': gun_provalari.get(g, []),
            }
            for g in hafta
        ])

    onceki = {'yil': yil if ay > 1 else yil - 1, 'ay': ay - 1 if ay > 1 else 12}
    sonraki = {'yil': yil if ay < 12 else yil + 1, 'ay': ay + 1 if ay < 12 else 1}
    return render(request, 'sahne/prova_takvim.html', {
        'haftalar': haftalar,
        'yil': yil, 'ay': ay, 'ay_adi': AY_ADLARI[ay],
        'gun_basliklari': ['Pzt', 'Sal', 'Çar', 'Per', 'Cum', 'Cmt', 'Paz'],
        'onceki': onceki if onceki['yil'] >= MIN_YIL else None,
        'sonraki': sonraki if sonraki['yil'] <= MAKS_YIL else None,
    })


@topluluk_gerekli
def prova_detay(request, pk):
    # Katılımcı olmayan oyuncu için kayıt "yok" sayılır (404): varlığı sızdırılmaz
    prova = get_object_or_404(
        gorunen_provalar(request)
        .select_related('senaryo', 'olusturan__profil')
        .prefetch_related('katilimcilar__profil', 'yoklamalar'),
        pk=pk,
    )
    katilimcilar = list(prova.katilimcilar.all())
    yoklamalar = {y.kullanici_id: y for y in prova.yoklamalar.all()}

    kadro = [{'kisi': k, 'yoklama': yoklamalar.get(k.pk)} for k in katilimcilar]
    sayim = Counter(
        y.durum for uid, y in yoklamalar.items()
        if any(k.pk == uid for k in katilimcilar)
    )
    benim = yoklamalar.get(request.user.pk)
    katilimci_miyim = any(k.pk == request.user.pk for k in katilimcilar)

    return render(request, 'sahne/prova_detay.html', {
        'prova': prova,
        'kadro': kadro,
        'yoklama_ozeti': {
            'evet': sayim[Yoklama.EVET],
            'belki': sayim[Yoklama.BELKI],
            'hayir': sayim[Yoklama.HAYIR],
            'bekleyen': len(katilimcilar) - sum(sayim.values()),
        },
        'katilimci_miyim': katilimci_miyim,
        'benim_yoklamam': benim,
        'yoklama_formu': YoklamaFormu(instance=benim) if katilimci_miyim else None,
    })


@yonetmen_gerekli
def prova_olustur(request):
    if request.method == 'POST':
        form = ProvaFormu(request.POST, topluluk=request.topluluk)
        if form.is_valid():
            with transaction.atomic():
                prova = form.save(commit=False)
                prova.topluluk = request.topluluk
                prova.olusturan = request.user
                prova.save()
                form.save_m2m()

                tekrar = form.cleaned_data.get('tekrar_hafta') or 0
                for hafta in range(1, tekrar + 1):
                    kopya = Prova.objects.create(
                        topluluk=request.topluluk, baslik=prova.baslik,
                        aciklama=prova.aciklama,
                        tarih=prova.tarih + timedelta(weeks=hafta),
                        saat=prova.saat, bitis_saati=prova.bitis_saati,
                        yer=prova.yer, senaryo=prova.senaryo, sahne=prova.sahne,
                        olusturan=request.user,
                    )
                    kopya.katilimcilar.set(prova.katilimcilar.all())
            if tekrar:
                messages.success(
                    request, f'“{prova.baslik}” için {tekrar + 1} haftalık prova serisi eklendi.'
                )
            else:
                messages.success(request, f'“{prova.baslik}” provası takvime eklendi.')
            return redirect(prova)
    else:
        form = ProvaFormu(topluluk=request.topluluk)
    return render(request, 'sahne/prova_form.html', {
        'form': form, 'baslik': 'Yeni Prova Planla',
    })


@yonetmen_gerekli
def prova_duzenle(request, pk):
    prova = get_object_or_404(request.topluluk.provalar, pk=pk)
    baslik = prova.baslik
    if request.method == 'POST':
        form = ProvaFormu(request.POST, instance=prova, topluluk=request.topluluk)
        if form.is_valid():
            form.save()
            messages.success(request, 'Prova güncellendi.')
            return redirect(prova)
    else:
        form = ProvaFormu(instance=prova, topluluk=request.topluluk)
    return render(request, 'sahne/prova_form.html', {
        'form': form, 'baslik': f'Provayı Düzenle: {baslik}', 'prova': prova,
    })


@yonetmen_gerekli
def prova_sil(request, pk):
    prova = get_object_or_404(request.topluluk.provalar, pk=pk)
    if request.method == 'POST':
        prova.delete()
        messages.success(request, 'Prova silindi.')
        return redirect('sahne:prova_listesi')
    return render(request, 'sahne/onay.html', {
        'baslik': 'Prova silinsin mi?',
        'mesaj': f'“{prova}” kalıcı olarak silinecek. Bu işlem geri alınamaz.',
        'geri_url': prova.get_absolute_url(),
        'buton': 'Evet, Sil',
        'tehlikeli': True,
    })


@topluluk_gerekli
@require_POST
def yoklama_ver(request, pk):
    """Kadrodaki üyenin provaya katılım yanıtını (RSVP) kaydeder."""
    prova = get_object_or_404(gorunen_provalar(request), pk=pk)
    if not prova.katilimcilar.filter(pk=request.user.pk).exists():
        messages.error(request, 'Bu provanın kadrosunda değilsiniz.')
    elif prova.gecti_mi:
        messages.error(request, 'Başlamış bir prova için yanıt verilemez.')
    else:
        mevcut = Yoklama.objects.filter(prova=prova, kullanici=request.user).first()
        form = YoklamaFormu(request.POST, instance=mevcut)
        if form.is_valid():
            yoklama = form.save(commit=False)
            yoklama.prova = prova
            yoklama.kullanici = request.user
            yoklama.save()
            messages.success(request, f'Yanıtınız kaydedildi: {yoklama.get_durum_display()}.')
        else:
            messages.error(request, 'Yanıt kaydedilemedi; lütfen bir seçenek işaretleyin.')
    return redirect(prova)


def takvim_ical(request, anahtar):
    """
    Kişisel takvim aboneliği (iCal). Kimlik doğrulama, adresteki gizli anahtarla
    yapılır; böylece Google/Apple/Outlook takvimleri oturumsuz abone olabilir.
    """
    profil = get_object_or_404(
        Profil.objects.select_related('kullanici'),
        takvim_anahtari=anahtar, kullanici__is_active=True,
    )
    kullanici = profil.kullanici
    yonetilen = kullanici.uyelikler.filter(rol=Uyelik.YONETMEN).values('topluluk_id')
    provalar = (
        Prova.objects.filter(Q(katilimcilar=kullanici) | Q(topluluk_id__in=yonetilen))
        .filter(tarih__gte=timezone.localdate() - timedelta(days=30))
        .select_related('senaryo')
        .distinct()
        .order_by('tarih', 'saat')
    )
    icerik = takvim_uret(
        provalar,
        f'Sahne Arkası — {profil.goruntulenecek_ad}',
        f'{request.scheme}://{request.get_host()}',
    )
    yanit = HttpResponse(icerik, content_type='text/calendar; charset=utf-8')
    yanit['Content-Disposition'] = 'inline; filename="sahne-arkasi.ics"'
    yanit['Cache-Control'] = 'private, max-age=600'
    return yanit
