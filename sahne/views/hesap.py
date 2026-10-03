"""Kimlik doğrulama, profil ve hesap yönetimi görünümleri."""
from django.conf import settings
from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth import views as auth_views
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.http import Http404
from django.shortcuts import redirect, render
from django.urls import reverse, reverse_lazy
from django.views.decorators.http import require_POST

from .. import throttle
from ..forms import (
    GirisFormu,
    HesapSilFormu,
    KayitFormu,
    KullaniciFormu,
    ParolaSifirlaFormu,
    ProfilFormu,
)
from ..models import Topluluk
from ._yetki import guvenli_yonlendirme


def anasayfa(request):
    """Karşılama sayfası. Giriş yapmış kullanıcı panele yönlendirilir."""
    if request.user.is_authenticated:
        return redirect('sahne:dashboard')
    return render(request, 'sahne/anasayfa.html')


class GirisGorunumu(auth_views.LoginView):
    template_name = 'sahne/giris.html'
    authentication_form = GirisFormu
    redirect_authenticated_user = True


def kayit(request):
    if request.user.is_authenticated:
        return redirect('sahne:dashboard')
    sonraki = request.POST.get('next') or request.GET.get('next', '')
    if request.method == 'POST':
        form = KayitFormu(request.POST)
        ip = throttle.istemci_ip(request)
        if throttle.kilitli_mi('kayit', ip, maks=settings.SA_KAYIT_MAKS_SAATTE):
            # Toplu sahte hesap açmayı (spam) yavaşlatır
            form.full_clean()
            form.add_error(
                None, 'Bu ağdan kısa sürede çok fazla hesap oluşturuldu. Lütfen daha sonra tekrar deneyin.'
            )
        elif form.is_valid():
            user = form.save()
            throttle.hata_kaydet('kayit', ip, sure=3600)
            login(request, user)
            messages.success(
                request,
                f'Aramıza hoş geldin, {user.profil.goruntulenecek_ad}! Perde açılıyor.',
            )
            return guvenli_yonlendirme(request, sonraki, 'sahne:topluluk_baslangic')
    else:
        form = KayitFormu()
    return render(request, 'sahne/kayit.html', {'form': form, 'next': sonraki})


@require_POST
def ziyaretci_girisi(request):
    """Parolasız, salt okunur ziyaretçi hesabıyla giriş (yalnızca ziyaretçi modu açıkken)."""
    if not settings.SA_ZIYARETCI_MODU:
        raise Http404
    kullanici = User.objects.filter(
        username=settings.SA_ZIYARETCI_KULLANICI, is_active=True, is_staff=False, is_superuser=False,
    ).first()
    if kullanici is None:
        raise Http404
    # Her giriş bir oturum satırı yazar; botların veritabanını şişirmesini önlemek için sınırlı
    ip = throttle.istemci_ip(request)
    if throttle.kilitli_mi('ziyaretci', ip, maks=settings.SA_ZIYARETCI_MAKS_SAATTE):
        messages.error(request, 'Çok fazla ziyaretçi girişi yapıldı. Lütfen biraz sonra tekrar deneyin.')
        return redirect('sahne:giris')
    throttle.hata_kaydet('ziyaretci', ip, sure=3600)
    login(request, kullanici, backend='django.contrib.auth.backends.ModelBackend')
    messages.info(request, 'Ziyaretçi olarak giriş yaptınız: sitenin tamamını gezebilirsiniz, değişiklik yapılamaz.')
    return redirect('sahne:dashboard')


class ParolaSifirlaGorunumu(auth_views.PasswordResetView):
    """Parola sıfırlama isteği; e-posta bombardımanına karşı IP başına saatlik sınır."""

    template_name = 'sahne/parola_sifirla.html'
    email_template_name = 'sahne/email/parola_sifirla.txt'
    subject_template_name = 'sahne/email/parola_sifirla_konu.txt'
    form_class = ParolaSifirlaFormu
    success_url = reverse_lazy('sahne:parola_sifirla_gonderildi')

    MAKS_ISTEK_SAATTE = 5

    def form_valid(self, form):
        ip = throttle.istemci_ip(self.request)
        if throttle.kilitli_mi('sifirla', ip, maks=self.MAKS_ISTEK_SAATTE):
            form.add_error(
                None, 'Çok fazla istek gönderdiniz. Lütfen bir saat sonra tekrar deneyin.'
            )
            return self.form_invalid(form)
        throttle.hata_kaydet('sifirla', ip, sure=3600)
        return super().form_valid(form)


# ---------------------------------------------------------------------------
# Profil ve hesap
# ---------------------------------------------------------------------------
@login_required
def profil(request):
    profil_nesnesi = request.user.profil
    if request.method == 'POST':
        kullanici_formu = KullaniciFormu(request.POST, instance=request.user, prefix='k')
        profil_formu = ProfilFormu(request.POST, instance=profil_nesnesi, prefix='p')
        if kullanici_formu.is_valid() and profil_formu.is_valid():
            kullanici_formu.save()
            profil_formu.save()
            messages.success(request, 'Profiliniz güncellendi.')
            return redirect('sahne:profil')
    else:
        kullanici_formu = KullaniciFormu(instance=request.user, prefix='k')
        profil_formu = ProfilFormu(instance=profil_nesnesi, prefix='p')

    ical_adresi = request.build_absolute_uri(
        reverse('sahne:takvim_ical', args=[profil_nesnesi.takvim_anahtarini_getir()])
    )
    return render(request, 'sahne/profil.html', {
        'kullanici_formu': kullanici_formu,
        'profil_formu': profil_formu,
        'ical_adresi': ical_adresi,
    })


@login_required
@require_POST
def takvim_anahtari_yenile(request):
    request.user.profil.takvim_anahtarini_yenile()
    messages.success(
        request,
        'Takvim bağlantınız yenilendi. Eski bağlantıyı kullanan aboneliklerin '
        'yeni adresle yeniden eklenmesi gerekir.',
    )
    return redirect('sahne:profil')


@login_required
def hesap_sil(request):
    """Hesabı ve kişisel verileri kalıcı olarak siler (KVKK silme hakkı)."""
    # Tek yönetmeni olduğu ve başka üyeleri bulunan topluluklar silmeyi engeller
    engelleyenler = [
        u.topluluk for u in request.user.uyelikler.select_related('topluluk')
        if u.yonetmen_mi and u.topluluk.yonetmen_sayisi == 1
        and u.topluluk.uyelikler.count() > 1
    ]
    if request.method == 'POST' and not engelleyenler:
        form = HesapSilFormu(request.user, request.POST)
        if form.is_valid():
            kullanici = request.user
            topluluk_idleri = list(kullanici.uyelikler.values_list('topluluk_id', flat=True))
            logout(request)
            kullanici.delete()
            # Üyesi kalmayan topluluklar (ve içerikleri) de silinir
            Topluluk.objects.filter(pk__in=topluluk_idleri, uyelikler__isnull=True).delete()
            messages.success(request, 'Hesabınız ve kişisel verileriniz silindi.')
            return redirect('sahne:anasayfa')
    else:
        form = HesapSilFormu(request.user)
    return render(request, 'sahne/hesap_sil.html', {
        'form': form, 'engelleyenler': engelleyenler,
    })
