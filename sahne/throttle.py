"""
Basit, bağımlılıksız kaba kuvvet (brute-force) koruması.

Önbellek (cache) tabanlı sabit pencere sayacı kullanır. Yerel bellek önbelleği
süreç başınadır; çok işçili dağıtımlarda paylaşımlı bir önbellek (Redis/DB)
tanımlamak korumayı güçlendirir.
"""
import hashlib

from django.conf import settings
from django.core.cache import cache


def istemci_ip(request):
    """İstemci IP'si; yalnızca güvenilen ters vekil arkasında X-Forwarded-For okunur."""
    if settings.SA_PROXY_ARKASINDA:
        yonlendirilen = request.META.get('HTTP_X_FORWARDED_FOR', '')
        if yonlendirilen:
            return yonlendirilen.split(',')[0].strip()
    return request.META.get('REMOTE_ADDR', '')


def _anahtar(ad, parcalar):
    ham = '|'.join(str(p).strip().lower() for p in parcalar)
    ozet = hashlib.sha256(ham.encode('utf-8')).hexdigest()[:32]
    return f'sa:throttle:{ad}:{ozet}'


def kilitli_mi(ad, *parcalar, maks=None):
    maks = maks if maks is not None else settings.SA_GIRIS_MAKS_DENEME
    return (cache.get(_anahtar(ad, parcalar)) or 0) >= maks


def hata_kaydet(ad, *parcalar, sure=None):
    """Başarısız denemeyi sayar ve güncel sayıyı döndürür."""
    sure = sure if sure is not None else settings.SA_GIRIS_KILIT_SANIYE
    anahtar = _anahtar(ad, parcalar)
    cache.add(anahtar, 0, sure)
    try:
        return cache.incr(anahtar)
    except ValueError:  # anahtar tam bu sırada süresi doldu
        cache.set(anahtar, 1, sure)
        return 1


def sifirla(ad, *parcalar):
    cache.delete(_anahtar(ad, parcalar))
