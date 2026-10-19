"""Genel sayfalar: gizlilik, hakkında, sağlık denetimi, uygulama (PWA) dosyaları ve hata sayfaları."""
import hashlib
import json

from django.conf import settings
from django.db import connection
from django.http import HttpResponse, HttpResponseServerError, JsonResponse
from django.shortcuts import render
from django.template import loader
from django.templatetags.static import static
from django.urls import reverse

TEMA_RENGI = '#0c0a0d'
# Çevrimdışı sayfasının ihtiyaç duyduğu statik dosyalar; servis çalışanı kurulurken önbelleğe alınır
ON_YUKLEME = (
    'sahne/vendor/bootstrap/bootstrap.min.css', 'sahne/vendor/fonts/fonts.css',
    'sahne/css/style.css', 'sahne/img/logo.svg',
)


def gizlilik(request):
    return render(request, 'sahne/gizlilik.html')


def hakkinda(request):
    return render(request, 'sahne/hakkinda.html')


def saglik(request):
    """Barındırıcı sağlık denetimi: uygulama ve veritabanı ayakta mı?"""
    try:
        with connection.cursor() as imlec:
            imlec.execute('SELECT 1')
    except Exception:
        return JsonResponse({'durum': 'hata'}, status=503)
    return JsonResponse({'durum': 'ok'})


def manifest(request):
    """Web uygulaması bildirimi (GR-03): site telefona uygulama olarak kurulabilir."""
    simge = lambda ad, boyut, **ek: {'src': static(f'sahne/img/{ad}'), 'sizes': boyut, 'type': 'image/png', **ek}  # noqa: E731
    return JsonResponse({
        'id': '/', 'name': 'Sahne Arkası', 'short_name': 'Sahne Arkası',
        'description': 'Tiyatro toplulukları için prova takvimi, senaryo, sohbet ve ekip yönetimi.',
        'lang': 'tr', 'start_url': '/', 'scope': '/', 'display': 'standalone',
        'background_color': TEMA_RENGI, 'theme_color': TEMA_RENGI,
        'icons': [
            simge('uygulama-192.png', '192x192'),
            simge('uygulama-512.png', '512x512'),
            simge('uygulama-maskable-512.png', '512x512', purpose='maskable'),
        ],
        'display_override': ['standalone', 'minimal-ui'],
        'launch_handler': {'client_mode': 'navigate-existing'},   # simgeye dokununca açık pencere kullanılır
        'categories': ['productivity', 'entertainment'],
        # Kurulum penceresindeki görüntüler (demo verisiyle yönetmen paneli)
        'screenshots': [
            {'src': static(f'sahne/img/{ad}'), 'sizes': boyut, 'type': 'image/webp',
             'form_factor': bicim, 'label': etiket}
            for ad, boyut, bicim, etiket in [
                ('ekran-telefon.webp', '375x812', 'narrow', 'Telefonda panel: yaklaşan provalar ve alt sekmeler'),
                ('ekran-genis.webp', '1280x800', 'wide', 'Geniş ekranda panel: provalar, duyurular ve topluluk özeti'),
            ]
        ],
        # Simgeye basılı tutunca çıkan kısayollar
        'shortcuts': [
            {'name': ad, 'short_name': kisa, 'url': reverse(url_adi), 'icons': [simge('uygulama-192.png', '192x192')]}
            for ad, kisa, url_adi in [
                ('Prova takvimi', 'Takvim', 'sahne:prova_takvim'),
                ('Provalar', 'Provalar', 'sahne:prova_listesi'),
                ('Topluluk sohbeti', 'Sohbet', 'sahne:sohbet'),
            ]
        ],
    }, content_type='application/manifest+json', json_dumps_params={'ensure_ascii': False})


def android_baglantilari(request):
    """Digital Asset Links: Android uygulaması (TWA) bu siteyi adres çubuğu olmadan açabilsin (GR-03 m2)."""
    eslesmeler = []
    if settings.SA_ANDROID_PAKET and settings.SA_ANDROID_SHA256:
        eslesmeler.append({
            'relation': ['delegate_permission/common.handle_all_urls'],
            'target': {'namespace': 'android_app', 'package_name': settings.SA_ANDROID_PAKET,
                       'sha256_cert_fingerprints': settings.SA_ANDROID_SHA256},
        })
    return JsonResponse(eslesmeler, safe=False)


def servis_calisani(request):
    """Servis çalışanı; kökten sunulur ki tüm sayfaları kapsasın. Kullanıcıya göre değişmez."""
    ayar = {
        'cevrimdisi': reverse('sahne:cevrimdisi'),
        'statik': settings.STATIC_URL,
        'statikler': [static(yol) for yol in ON_YUKLEME],
        'simge': static('sahne/img/uygulama-192.png'),   # Web Push bildirimindeki simge
    }
    # Önbellek adı ön yükleme listesinden türer: statik dosya (özeti) değişince eski önbellek silinir
    ayar['surum'] = hashlib.sha256(json.dumps(ayar, sort_keys=True).encode()).hexdigest()[:12]
    yanit = HttpResponse(
        loader.render_to_string('sahne/sw.js', {'ayar': json.dumps(ayar)}),
        content_type='application/javascript; charset=utf-8',
    )
    yanit['Cache-Control'] = 'no-cache'
    return yanit


def cevrimdisi(request):
    """Bağlantı yokken gösterilen sayfa. İstek bağlamı verilmez: kullanıcıya özel hiçbir veri içeremez."""
    return HttpResponse(loader.render_to_string('sahne/cevrimdisi.html'))


def hata_404(request, exception=None):
    return render(request, 'sahne/404.html', status=404)


def hata_500(request):
    # Bağlam işlemcileri (veritabanı) kullanılmaz; hata sayfası her koşulda açılmalı
    sablon = loader.get_template('sahne/500.html')
    return HttpResponseServerError(sablon.render())
