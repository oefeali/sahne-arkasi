"""Etkin topluluk / rol belirleme ara katmanı."""
from .models import Profil

OTURUM_ANAHTARI = 'aktif_topluluk_id'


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
