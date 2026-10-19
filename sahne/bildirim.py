"""Web Push bildirimleri (GR-02/03 m3): tarayıcının push servisine uçtan uca şifreli ileti gönderir (RFC 8291)."""
import json
import logging
import threading
from urllib.parse import urlsplit

from django.conf import settings
from django.db import connection, transaction
from pywebpush import WebPushException, webpush

from .models import BildirimAboneligi

logger = logging.getLogger(__name__)

MAKS_CIHAZ = 10                      # kullanıcı başına abonelik; fazlası en eskiden silinir
ZAMAN_ASIMI = 10                     # saniye, push servisi başına
# Sunucu tarayıcının verdiği adrese istek atar: yalnızca bilinen push servisleri (SSRF'e karşı)
TAM_ADLAR = ('fcm.googleapis.com',)
SONEKLER = ('.push.services.mozilla.com', '.push.apple.com', '.notify.windows.com')


def etkin():
    return bool(settings.SA_VAPID_ACIK and settings.SA_VAPID_GIZLI)


def push_adresi_mi(adres):
    try:
        parca = urlsplit(adres)
        port = parca.port
    except ValueError:
        return False
    ad = (parca.hostname or '').lower()
    return (parca.scheme == 'https' and port in (None, 443) and not parca.username
            and (ad in TAM_ADLAR or ad.endswith(SONEKLER)))


def gonder(kullanicilar, baslik, govde, url, etiket=''):
    """Kullanıcıların tüm cihazlarına bildirim gönderir; ulaşılan cihaz sayısını döndürür, hata yükseltmez."""
    if not etkin():
        return 0
    veri = json.dumps({'baslik': baslik, 'govde': govde, 'url': url, 'etiket': etiket}, ensure_ascii=False)
    ulasan = 0
    for abone in BildirimAboneligi.objects.filter(kullanici__in=kullanicilar):
        try:
            webpush(
                {'endpoint': abone.endpoint, 'keys': {'p256dh': abone.p256dh, 'auth': abone.auth}}, veri,
                vapid_private_key=settings.SA_VAPID_GIZLI,
                vapid_claims={'sub': settings.SA_VAPID_ILETISIM},   # webpush sözlüğü değiştirir: her seferinde yenisi
                ttl=12 * 3600, timeout=ZAMAN_ASIMI,
            )
            ulasan += 1
        except WebPushException as hata:
            kod = getattr(hata.response, 'status_code', None)
            if kod in (404, 410):
                abone.delete()   # tarayıcı aboneliği bıraktı (izin kaldırıldı, uygulama silindi)
            else:
                logger.warning('Bildirim gönderilemedi (HTTP %s): abonelik %s', kod, abone.pk)
        except Exception:
            logger.exception('Bildirim gönderilemedi: abonelik %s', abone.pk)
    return ulasan


def arka_planda(kullanicilar, *args, **kwargs):
    """İşlem onaylanınca ayrı iş parçacığında gönderir: istek push servislerini beklemez."""
    def calistir():
        try:
            gonder(kullanicilar, *args, **kwargs)
        finally:
            connection.close()   # bu iş parçacığının kendi veritabanı bağlantısı

    # shortcut: süreç yeniden başlarsa yoldaki bildirim kaybolur; kalıcılık gerekirse bir iş kuyruğuna (Celery vb.) taşı
    transaction.on_commit(lambda: threading.Thread(target=calistir, daemon=True).start())
