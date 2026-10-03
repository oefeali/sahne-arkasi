"""Etkin topluluk / rol belirleme ve ziyaretçi koruma ara katmanları."""
from django.conf import settings
from django.contrib import messages
from django.shortcuts import redirect
from django.urls import reverse
from django.utils.cache import patch_cache_control
from django.utils.http import url_has_allowed_host_and_scheme

from .models import Profil

OTURUM_ANAHTARI = 'aktif_topluluk_id'

IZIN_POLITIKASI = 'camera=(), microphone=(), geolocation=(), payment=(), usb=()'


class GuvenlikBasliklariMiddleware:
    """
    Her yanıta savunma derinliği başlıkları ekler:

    - ``Content-Security-Policy``: olası bir XSS açığının etkisini sınırlar (satır içi betik yok).
    - ``Permissions-Policy`` / ``Cross-Origin-Resource-Policy``: gereksiz tarayıcı yeteneklerini
      ve çapraz-site gömmeyi kapatır.
    - Oturum açmış kullanıcıya giden HTML sayfalar ``no-store`` olur; böylece çıkıştan sonra
      "geri" tuşu (paylaşılan bilgisayarda) özel sayfaları göstermez.
    Görünümlerin kendi ayarladığı başlıklar ezilmez.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        yanit = self.get_response(request)
        if settings.SA_CSP:
            yanit.setdefault('Content-Security-Policy', settings.SA_CSP)
        yanit.setdefault('Permissions-Policy', IZIN_POLITIKASI)
        yanit.setdefault('Cross-Origin-Resource-Policy', 'same-origin')

        kullanici = getattr(request, 'user', None)
        if (
            kullanici is not None and kullanici.is_authenticated
            and 'Cache-Control' not in yanit
            and yanit.get('Content-Type', '').startswith('text/html')
        ):
            patch_cache_control(yanit, private=True, no_store=True)
        return yanit


class AktifToplulukMiddleware:
    """
    Her isteğe şu nitelikleri ekler:

    - ``request.uyelikler`` : kullanıcının tüm üyelikleri
    - ``request.uyelik``    : etkin topluluktaki üyelik (rol burada)
    - ``request.topluluk``  : etkin topluluk

    Etkin topluluk oturumda tutulur; geçersizse ilk üyelik seçilir.
    Tüm görünümler verileri ``request.topluluk`` ile sınırlar; bu, topluluklar
    arası veri sızıntısını (IDOR) önleyen merkezî noktadır.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        request.uyelikler = []
        request.uyelik = None
        request.topluluk = None

        kullanici = getattr(request, 'user', None)
        if kullanici is not None and kullanici.is_authenticated:
            if not hasattr(kullanici, 'profil'):
                # Kendini onaran güvenlik ağı: profili olmayan hesap (eski veri, içe aktarma,
                # yarım kalmış kayıt) şablonlarda hata vermesin. Olumsuz sonuç önbelleğe
                # alındığı için önce temizlenir.
                Profil.objects.get_or_create(kullanici=kullanici)
                kullanici._state.fields_cache.pop('profil', None)
            uyelikler = list(
                kullanici.uyelikler.select_related('topluluk').order_by('topluluk__ad')
            )
            request.uyelikler = uyelikler
            secili_id = request.session.get(OTURUM_ANAHTARI)
            secili = next(
                (u for u in uyelikler if u.topluluk_id == secili_id), None
            )
            if secili is None and uyelikler:
                secili = uyelikler[0]
            if secili is not None:
                if request.session.get(OTURUM_ANAHTARI) != secili.topluluk_id:
                    request.session[OTURUM_ANAHTARI] = secili.topluluk_id
                request.uyelik = secili
                request.topluluk = secili.topluluk

        return self.get_response(request)


def ziyaretci_mi(kullanici):
    """Verilen kullanıcı salt okunur ziyaretçi hesabı mı?"""
    return (
        kullanici is not None
        and kullanici.is_authenticated
        and kullanici.username == settings.SA_ZIYARETCI_KULLANICI
    )


class ZiyaretciKorumaMiddleware:
    """
    Ziyaretçi hesabını SUNUCU tarafında salt okunur yapar: değiştirici (POST vb.)
    istekler ve hesap/parola/yönetim sayfaları engellenir. Yalnızca çıkış serbesttir.
    Arayüzde düğmelerin gizlenmesine güvenilmez; asıl koruma burasıdır.
    """

    GUVENLI_YONTEMLER = {'GET', 'HEAD', 'OPTIONS'}
    YASAK_ONEKLER = ('/profil/', '/parola/', '/yonetim/')

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if ziyaretci_mi(getattr(request, 'user', None)):
            yol = request.path
            cikis = reverse('sahne:cikis')
            yasak = yol.startswith(self.YASAK_ONEKLER)
            degistirici = request.method not in self.GUVENLI_YONTEMLER and yol != cikis
            if yasak or degistirici:
                messages.info(
                    request,
                    'Ziyaretçi modunda değişiklik yapılamaz. Sitenin tamamını gezebilirsiniz; '
                    'denemek için kendi hesabınızı oluşturun.',
                )
                geri = request.META.get('HTTP_REFERER', '')
                if (
                    not yasak and geri and url_has_allowed_host_and_scheme(
                        geri, allowed_hosts={request.get_host()}, require_https=request.is_secure()
                    )
                ):
                    return redirect(geri)
                return redirect('sahne:dashboard')
        return self.get_response(request)
