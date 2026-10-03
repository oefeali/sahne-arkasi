"""
Basit, bağımlılıksız kaba kuvvet (brute-force) koruması.

Önbellek (cache) tabanlı sabit pencere sayacı kullanır. Üretimde sayaçlar tüm işçi
süreçlerce paylaşılsın diye veritabanı önbelleği kullanılır (bkz. settings/prod.py);
yerel bellek önbelleği süreç başınadır ve her işçi kendi sayacını tutar.
"""
import hashlib

from django.conf import settings
from django.core.cache import cache


def istemci_ip(request):
    """
    İstemci IP'si.

    Ters vekil arkasında X-Forwarded-For okunur; fakat başlığın SOL tarafını istemci
    kendisi yazabilir (sahte `X-Forwarded-For: 1.2.3.4` ile her istekte "yeni IP" olunabilir
    ve IP başına sınırlar etkisiz kalır). Bu yüzden güvenilir vekillerin eklediği SAĞDAKİ
    değer kullanılır: `SA_VEKIL_SAYISI` vekil varsa sağdan o kadarıncı adres istemcidir.
    """
    if settings.SA_PROXY_ARKASINDA:
        parcalar = [
            p.strip() for p in request.META.get('HTTP_X_FORWARDED_FOR', '').split(',') if p.strip()
        ]
        sayi = settings.SA_VEKIL_SAYISI
        if len(parcalar) >= sayi:
            return parcalar[-sayi]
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
