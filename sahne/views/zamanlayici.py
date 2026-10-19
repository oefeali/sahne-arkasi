"""Zamanlayıcı ucu (GR-04): Render'ın ücretsiz planında cron yok; GitHub Actions saatte bir buraya POST eder."""
import hmac
import io
import logging

from django.conf import settings
from django.core.management import call_command
from django.http import Http404, HttpResponse, HttpResponseNotAllowed
from django.views.decorators.csrf import csrf_exempt

from .. import throttle

logger = logging.getLogger(__name__)

MAKS_ISTEK_SAATTE = 10  # IP başına; saatlik çalışma ve birkaç yeniden deneme için yeterli


@csrf_exempt  # çerez kullanılmaz; kimlik Authorization başlığındaki anahtarla doğrulanır
def hatirlat(request):
    """`prova_hatirlat` komutunu çalıştırıp özetini döndürür; aynı kişiye ikinci hatırlatmayı komut engeller."""
    anahtar = settings.SA_ZAMANLAYICI_ANAHTARI
    if not anahtar:
        raise Http404
    if request.method != 'POST':
        return HttpResponseNotAllowed(['POST'])
    ip = throttle.istemci_ip(request)
    if throttle.kilitli_mi('zamanlayici', ip, maks=MAKS_ISTEK_SAATTE):
        return HttpResponse(status=429)
    throttle.hata_kaydet('zamanlayici', ip, sure=3600)
    # Bayt olarak karşılaştırılır: ASCII dışı bir başlık compare_digest'te TypeError (500) vermesin
    gelen = request.headers.get('Authorization', '').encode()
    if not hmac.compare_digest(gelen, f'Bearer {anahtar}'.encode()):
        logger.warning('Zamanlayıcı: geçersiz anahtar (%s)', ip)
        return HttpResponse(status=403)
    cikti = io.StringIO()
    call_command('prova_hatirlat', stdout=cikti, no_color=True)
    return HttpResponse(cikti.getvalue(), content_type='text/plain; charset=utf-8')
