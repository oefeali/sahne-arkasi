"""Yetki dekoratörleri ve topluluk kapsamlı sorgu yardımcıları."""
from functools import wraps

from django.contrib import messages
from django.contrib.auth.views import redirect_to_login
from django.shortcuts import redirect
from django.utils.http import url_has_allowed_host_and_scheme

from ..models import Karakter, Prova


def topluluk_gerekli(view_func):
    """Giriş yapmış ve bir topluluğa üye kullanıcı gerektirir."""

    @wraps(view_func)
    def _sarmalanmis(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect_to_login(request.get_full_path())
        if request.topluluk is None:
            messages.info(
                request, 'Devam etmek için bir topluluk kurun ya da davet koduyla katılın.'
            )
            return redirect('sahne:topluluk_baslangic')
        return view_func(request, *args, **kwargs)

    return _sarmalanmis


def yonetmen_gerekli(view_func):
    """Etkin toplulukta Yönetmen rolü gerektirir."""

    @wraps(view_func)
    @topluluk_gerekli
    def _sarmalanmis(request, *args, **kwargs):
        if not request.uyelik.yonetmen_mi:
            messages.error(request, 'Bu işlem için Yönetmen yetkisi gereklidir.')
            return redirect('sahne:dashboard')
        return view_func(request, *args, **kwargs)

    return _sarmalanmis


def gorunen_provalar(request):
    """Kullanıcının etkin toplulukta görebileceği provalar (yönetmen: tümü)."""
    provalar = Prova.objects.filter(topluluk=request.topluluk)
    if not request.uyelik.yonetmen_mi:
        provalar = provalar.filter(katilimcilar=request.user)
    return provalar


def topluluk_karakterleri(request):
    return Karakter.objects.filter(senaryo__topluluk=request.topluluk)


def guvenli_yonlendirme(request, adres, varsayilan):
    """`next` benzeri kullanıcı girdisi yalnızca aynı siteye yönlendiriyorsa kullanılır."""
    if adres and url_has_allowed_host_and_scheme(
        adres, allowed_hosts={request.get_host()}, require_https=request.is_secure()
    ):
        return redirect(adres)
    return redirect(varsayilan)
