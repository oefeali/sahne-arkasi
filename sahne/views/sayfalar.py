"""Genel sayfalar: gizlilik, hakkında, sağlık denetimi ve hata sayfaları."""
from django.db import connection
from django.http import HttpResponseServerError, JsonResponse
from django.shortcuts import render
from django.template import loader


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


def hata_404(request, exception=None):
    return render(request, 'sahne/404.html', status=404)


def hata_500(request):
    # Bağlam işlemcileri (veritabanı) kullanılmaz; hata sayfası her koşulda açılmalı
    sablon = loader.get_template('sahne/500.html')
    return HttpResponseServerError(sablon.render())
