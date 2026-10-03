"""Prova çakışma denetimi (aynı mekân veya aynı oyuncular, örtüşen saatlerde)."""
from datetime import datetime

from django.utils import timezone

from .models import VARSAYILAN_PROVA_SURESI, Prova


def cakismalari_bul(topluluk, tarih, saat, bitis_saati, yer, katilimci_idleri, haric_pk=None):
    """
    Aynı topluluktaki, verilen aralıkla örtüşen ve mekân/oyuncu paylaşan
    provaları ``[(prova, [sebepler]), ...]`` olarak döndürür.

    Yalnızca aynı topluluğun provaları taranır; başka toplulukların verisi
    sızdırılmaz.
    """
    baslangic = timezone.make_aware(datetime.combine(tarih, saat))
    bitis = (
        timezone.make_aware(datetime.combine(tarih, bitis_saati))
        if bitis_saati else baslangic + VARSAYILAN_PROVA_SURESI
    )
    katilimci_idleri = set(katilimci_idleri)
    yer_anahtari = (yer or '').strip().lower()

    adaylar = (
        Prova.objects.filter(topluluk=topluluk, tarih=tarih)
        .prefetch_related('katilimcilar__profil')
    )
    if haric_pk:
        adaylar = adaylar.exclude(pk=haric_pk)

    bulunan = []
    for aday in adaylar:
        if not (baslangic < aday.bitis and aday.baslangic < bitis):
            continue
        sebepler = []
        if yer_anahtari and yer_anahtari == (aday.yer or '').strip().lower():
            sebepler.append(f'aynı mekân ({aday.yer})')
        ortak = [k for k in aday.katilimcilar.all() if k.pk in katilimci_idleri]
        if ortak:
            adlar = [k.profil.goruntulenecek_ad for k in ortak[:3]]
            ek = f' +{len(ortak) - 3}' if len(ortak) > 3 else ''
            sebepler.append('aynı oyuncular: ' + ', '.join(adlar) + ek)
        if sebepler:
            bulunan.append((aday, sebepler))
    return bulunan
