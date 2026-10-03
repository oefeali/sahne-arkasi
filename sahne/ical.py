"""Bağımlılıksız iCalendar (RFC 5545) üretici — takvim aboneliği için."""
from datetime import UTC

from django.utils import timezone

_SATIR_SONU = '\r\n'


def _kacis(metin):
    return (
        (metin or '')
        .replace('\\', '\\\\')
        .replace(';', '\\;')
        .replace(',', '\\,')
        .replace('\r\n', '\\n')
        .replace('\n', '\\n')
        .replace('\r', '\\n')
    )


def _katla(satir):
    """RFC 5545: 75 oktetten uzun satırlar bir boşlukla devam edecek şekilde katlanır."""
    ham = satir.encode('utf-8')
    if len(ham) <= 75:
        return satir
    parcalar, mevcut = [], b''
    for karakter in satir:
        k = karakter.encode('utf-8')
        sinir = 75 if not parcalar else 74  # devam satırları baştaki boşlukla 75
        if len(mevcut) + len(k) > sinir:
            parcalar.append(mevcut)
            mevcut = b''
        mevcut += k
    parcalar.append(mevcut)
    return _SATIR_SONU.join(
        (p if i == 0 else b' ' + p).decode('utf-8') for i, p in enumerate(parcalar)
    )


def _utc(dt):
    return dt.astimezone(UTC).strftime('%Y%m%dT%H%M%SZ')


def takvim_uret(provalar, takvim_adi, site_url):
    """Prova kayıtlarından VCALENDAR metni üretir."""
    simdi = _utc(timezone.now())
    satirlar = [
        'BEGIN:VCALENDAR',
        'VERSION:2.0',
        'PRODID:-//Sahne Arkasi//Prova Takvimi//TR',
        'CALSCALE:GREGORIAN',
        'METHOD:PUBLISH',
        f'X-WR-CALNAME:{_kacis(takvim_adi)}',
        'X-WR-TIMEZONE:Europe/Istanbul',
    ]
    for prova in provalar:
        aciklama = prova.aciklama or ''
        if prova.senaryo_id:
            aciklama = (aciklama + f'\nSenaryo: {prova.senaryo.baslik}').strip()
        aciklama = (aciklama + f'\n{site_url}{prova.get_absolute_url()}').strip()
        satirlar += [
            'BEGIN:VEVENT',
            f'UID:prova-{prova.pk}@sahnearkasi',
            f'DTSTAMP:{simdi}',
            f'DTSTART:{_utc(prova.baslangic)}',
            f'DTEND:{_utc(prova.bitis)}',
            f'SUMMARY:{_kacis(prova.baslik)}',
        ]
        if prova.yer:
            satirlar.append(f'LOCATION:{_kacis(prova.yer)}')
        satirlar += [
            f'DESCRIPTION:{_kacis(aciklama)}',
            'END:VEVENT',
        ]
    satirlar.append('END:VCALENDAR')
    return _SATIR_SONU.join(_katla(s) for s in satirlar) + _SATIR_SONU
