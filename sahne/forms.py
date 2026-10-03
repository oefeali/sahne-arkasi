"""SAHNE ARKASI — formlar."""
from datetime import timedelta

from django import forms
from django.conf import settings
from django.contrib.auth.forms import (
    AuthenticationForm,
    PasswordChangeForm,
    PasswordResetForm,
    SetPasswordForm,
    UserCreationForm,
)
from django.contrib.auth.models import User
from django.db import transaction
from django.utils import timezone

from . import throttle
from .cakisma import cakismalari_bul
from .models import (
    Duyuru,
    Gorev,
    Karakter,
    KarakterNotu,
    Profil,
    Prova,
    Senaryo,
    Topluluk,
    Uyelik,
    Yoklama,
)
from .validators import izinli_uzantilar_metni


# ---------------------------------------------------------------------------
# Yardımcı: Bootstrap sınıflarını tüm alanlara otomatik uygula
# ---------------------------------------------------------------------------
class BootstrapFormMixin:
    """Tüm widget'lara form-control / form-select sınıflarını ekler."""

    def _bootstrap_uygula(self):
        for alan in self.fields.values():
            widget = alan.widget
            mevcut = widget.attrs.get('class', '')
            if isinstance(widget, (forms.CheckboxInput, forms.CheckboxSelectMultiple)):
                widget.attrs['class'] = (mevcut + ' form-check-input').strip()
            elif isinstance(widget, forms.SelectMultiple):
                widget.attrs['class'] = (mevcut + ' form-select').strip()
                widget.attrs.setdefault('size', '6')
            elif isinstance(widget, forms.Select):
                widget.attrs['class'] = (mevcut + ' form-select').strip()
            else:
                widget.attrs['class'] = (mevcut + ' form-control').strip()


def _uyeler(topluluk, roller=None):
    """Bir topluluğun (isteğe bağlı olarak belirli rollerdeki) kullanıcıları."""
    sorgu = User.objects.filter(uyelikler__topluluk=topluluk)
    if roller:
        sorgu = sorgu.filter(uyelikler__rol__in=roller)
    return sorgu.select_related('profil').distinct().order_by('first_name', 'username')


def uye_etiketi(kullanici):
    """Kullanıcı seçeneklerinde görünen ad ve kullanıcı adını birlikte gösterir."""
    return f'{kullanici.profil.goruntulenecek_ad} (@{kullanici.username})'


# ---------------------------------------------------------------------------
# Hesap
# ---------------------------------------------------------------------------
class KayitFormu(BootstrapFormMixin, UserCreationForm):
    """Kayıt formu. Rol seçilemez: roller topluluk içinde yönetmence atanır."""

    ad_soyad = forms.CharField(label='Ad Soyad', max_length=150)
    email = forms.EmailField(
        label='E-posta',
        help_text='Parola sıfırlama ve prova hatırlatmaları için kullanılır.',
    )

    class Meta:
        model = User
        fields = ['username', 'ad_soyad', 'email', 'password1', 'password2']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._bootstrap_uygula()

    def clean_email(self):
        email = self.cleaned_data['email'].strip()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError('Bu e-posta adresiyle zaten bir hesap var.')
        return email

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data['email']
        ad_soyad = self.cleaned_data['ad_soyad'].strip()
        parcalar = ad_soyad.split(' ', 1)
        user.first_name = parcalar[0]
        user.last_name = parcalar[1] if len(parcalar) > 1 else ''
        if commit:
            # Atomik: sinyalle oluşan profil adımı başarısız olursa kullanıcı da geri alınır
            # (aksi halde profilsiz, "yarım" bir hesap veritabanında kalırdı).
            with transaction.atomic():
                user.save()
                profil = user.profil  # sinyalle oluşturuldu
                profil.sahne_adi = ad_soyad
                profil.save(update_fields=['sahne_adi'])
        return user


class GirisFormu(BootstrapFormMixin, AuthenticationForm):
    """Giriş formu + kaba kuvvet koruması (IP + kullanıcı adı başına kilit)."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._bootstrap_uygula()
        self.fields['username'].label = 'Kullanıcı Adı'
        self.fields['password'].label = 'Parola'

    def clean(self):
        kadi = self.data.get('username', '')
        ip = throttle.istemci_ip(self.request) if self.request else ''
        if throttle.kilitli_mi('giris', ip, kadi):
            raise forms.ValidationError(
                'Çok fazla hatalı deneme yaptınız. Lütfen biraz bekleyip tekrar deneyin.',
                code='kilitli',
            )
        try:
            temiz = super().clean()
        except forms.ValidationError:
            throttle.hata_kaydet('giris', ip, kadi)
            raise
        throttle.sifirla('giris', ip, kadi)
        return temiz


class ParolaSifirlaFormu(BootstrapFormMixin, PasswordResetForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._bootstrap_uygula()


class YeniParolaFormu(BootstrapFormMixin, SetPasswordForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._bootstrap_uygula()


class ParolaDegistirFormu(BootstrapFormMixin, PasswordChangeForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._bootstrap_uygula()


class KullaniciFormu(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = User
        fields = ['first_name', 'last_name', 'email']
        labels = {'first_name': 'Ad', 'last_name': 'Soyad', 'email': 'E-posta'}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['email'].required = True
        self._bootstrap_uygula()

    def clean_email(self):
        email = self.cleaned_data['email'].strip()
        if User.objects.filter(email__iexact=email).exclude(pk=self.instance.pk).exists():
            raise forms.ValidationError('Bu e-posta adresi başka bir hesapta kayıtlı.')
        return email


class ProfilFormu(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Profil
        fields = ['sahne_adi', 'biyografi']
        labels = {'sahne_adi': 'Sahne adı', 'biyografi': 'Biyografi'}
        widgets = {'biyografi': forms.Textarea(attrs={'rows': 4})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._bootstrap_uygula()


class HesapSilFormu(BootstrapFormMixin, forms.Form):
    parola = forms.CharField(
        label='Parolanız', widget=forms.PasswordInput(attrs={'autocomplete': 'current-password'})
    )

    def __init__(self, kullanici, *args, **kwargs):
        self.kullanici = kullanici
        super().__init__(*args, **kwargs)
        self._bootstrap_uygula()

    def clean_parola(self):
        if not self.kullanici.check_password(self.cleaned_data['parola']):
            raise forms.ValidationError('Parola hatalı.')
        return self.cleaned_data['parola']


# ---------------------------------------------------------------------------
# Topluluk
# ---------------------------------------------------------------------------
class ToplulukFormu(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Topluluk
        fields = ['ad', 'aciklama']
        widgets = {
            'ad': forms.TextInput(attrs={'placeholder': 'ör. Kandil Sahne Topluluğu'}),
            'aciklama': forms.Textarea(attrs={'rows': 3}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._bootstrap_uygula()


class ToplulukKatilFormu(BootstrapFormMixin, forms.Form):
    kod = forms.CharField(
        label='Davet kodu', max_length=20,
        widget=forms.TextInput(attrs={
            'placeholder': 'ör. K7QM2XPD', 'autocomplete': 'off',
            'style': 'text-transform:uppercase; letter-spacing:0.2em;',
        }),
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._bootstrap_uygula()

    def clean_kod(self):
        return (
            self.cleaned_data['kod'].strip().upper().replace('-', '').replace(' ', '')
        )


# ---------------------------------------------------------------------------
# Senaryo
# ---------------------------------------------------------------------------
class SenaryoFormu(BootstrapFormMixin, forms.ModelForm):
    # Modelde değil, yalnızca formda: bu kayıtta ne değiştiğini açıklar
    degisiklik_notu = forms.CharField(
        label='Değişiklik notu', max_length=255, required=False,
        help_text='Bu sürümde ne değişti? (sürüm geçmişinde görünür)',
    )

    class Meta:
        model = Senaryo
        fields = ['baslik', 'ozet', 'versiyon', 'icerik', 'dosya']
        widgets = {
            'ozet': forms.Textarea(attrs={'rows': 3}),
            'icerik': forms.Textarea(attrs={'rows': 14}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['dosya'].help_text = (
            f'İzin verilen türler: {izinli_uzantilar_metni()} · '
            f'en fazla {settings.SA_MAKS_DOSYA_MB} MB.'
        )
        self.fields['dosya'].widget.attrs['accept'] = '.pdf,.doc,.docx,.odt,.rtf,.txt'
        self._bootstrap_uygula()


# ---------------------------------------------------------------------------
# Prova + yoklama
# ---------------------------------------------------------------------------
class ProvaFormu(BootstrapFormMixin, forms.ModelForm):
    tekrar_hafta = forms.IntegerField(
        label='Haftalık tekrar', min_value=0, max_value=12, initial=0, required=False,
        help_text='Aynı prova, kaç hafta daha aynı gün ve saatte tekrarlansın? (0 = tek seferlik)',
    )
    cakismayi_yoksay = forms.BooleanField(
        label='Çakışmalara rağmen kaydet', required=False,
    )

    class Meta:
        model = Prova
        fields = [
            'baslik', 'tarih', 'saat', 'bitis_saati', 'yer',
            'senaryo', 'katilimcilar', 'aciklama',
        ]
        widgets = {
            'tarih': forms.DateInput(attrs={'type': 'date'}, format='%Y-%m-%d'),
            'saat': forms.TimeInput(attrs={'type': 'time'}, format='%H:%M'),
            'bitis_saati': forms.TimeInput(attrs={'type': 'time'}, format='%H:%M'),
            'aciklama': forms.Textarea(attrs={'rows': 3}),
            'katilimcilar': forms.CheckboxSelectMultiple(),
        }

    def __init__(self, *args, topluluk, **kwargs):
        super().__init__(*args, **kwargs)
        self.topluluk = topluluk
        self.yeni = self.instance.pk is None
        self.cakismalar = []

        self.fields['tarih'].input_formats = ['%Y-%m-%d']
        self.fields['saat'].input_formats = ['%H:%M', '%H:%M:%S']
        self.fields['bitis_saati'].input_formats = ['%H:%M', '%H:%M:%S']
        self.fields['katilimcilar'].queryset = _uyeler(
            topluluk, [Uyelik.OYUNCU, Uyelik.TEKNIK]
        )
        self.fields['katilimcilar'].label_from_instance = uye_etiketi
        self.fields['senaryo'].queryset = topluluk.senaryolar.all()
        self.fields['senaryo'].required = False
        if not self.yeni:
            del self.fields['tekrar_hafta']
        self._bootstrap_uygula()

    def clean(self):
        temiz = super().clean()
        tarih, saat = temiz.get('tarih'), temiz.get('saat')
        if not tarih or not saat:
            return temiz

        if self.yeni and tarih < timezone.localdate():
            self.add_error('tarih', 'Geçmiş bir tarihe prova eklenemez.')
            return temiz

        # Çakışma denetimi (tekrarlanan haftalar dahil)
        tekrar = temiz.get('tekrar_hafta') or 0
        katilimci_idleri = [k.pk for k in temiz.get('katilimcilar', [])]
        cakismalar = []
        for hafta in range(tekrar + 1):
            gun = tarih + timedelta(weeks=hafta)
            for prova, sebepler in cakismalari_bul(
                self.topluluk, gun, saat, temiz.get('bitis_saati'),
                temiz.get('yer'), katilimci_idleri,
                haric_pk=self.instance.pk,
            ):
                cakismalar.append((gun, prova, sebepler))
        self.cakismalar = cakismalar
        if cakismalar and not temiz.get('cakismayi_yoksay'):
            mesajlar = [
                f'{gun:%d.%m.%Y} — “{prova.baslik}” ({prova.saat:%H:%M}) ile çakışıyor: '
                + '; '.join(sebepler)
                for gun, prova, sebepler in cakismalar[:5]
            ]
            self.add_error(None, forms.ValidationError([
                'Çakışma tespit edildi.',
                *mesajlar,
                'Yine de kaydetmek için “Çakışmalara rağmen kaydet” kutusunu işaretleyin.',
            ]))
        return temiz


class YoklamaFormu(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Yoklama
        fields = ['durum', 'not_metni']
        labels = {'durum': 'Yanıtınız', 'not_metni': 'Not (isteğe bağlı)'}
        widgets = {
            'durum': forms.RadioSelect,
            'not_metni': forms.TextInput(attrs={'placeholder': 'ör. 19:30\'da yetişirim'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Model alanının varsayılanı olmadığından Django boş bir "---------" seçeneği
        # ekler; yanıt zorunlu olduğu için yalnızca gerçek seçenekler sunulur.
        self.fields['durum'].choices = Yoklama.DURUM_SECENEKLERI
        self.fields['durum'].widget.attrs.pop('class', None)
        self.fields['not_metni'].widget.attrs['class'] = 'form-control'


# ---------------------------------------------------------------------------
# Karakter, not, duyuru, görev
# ---------------------------------------------------------------------------
class KarakterFormu(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Karakter
        fields = ['ad', 'senaryo', 'grup', 'oyuncu', 'aciklama']
        widgets = {
            'aciklama': forms.Textarea(attrs={'rows': 3}),
            'grup': forms.TextInput(attrs={'placeholder': 'ör. Periler, Âşıklar, Saray'}),
        }

    def __init__(self, *args, topluluk, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['senaryo'].queryset = topluluk.senaryolar.all()
        self.fields['oyuncu'].queryset = _uyeler(topluluk, [Uyelik.OYUNCU])
        self.fields['oyuncu'].label_from_instance = uye_etiketi
        self.fields['oyuncu'].required = False
        self._bootstrap_uygula()

    def clean(self):
        temiz = super().clean()
        ad, senaryo = temiz.get('ad'), temiz.get('senaryo')
        if ad and senaryo:
            cakisan = Karakter.objects.filter(senaryo=senaryo, ad__iexact=ad.strip())
            if self.instance.pk:
                cakisan = cakisan.exclude(pk=self.instance.pk)
            if cakisan.exists():
                self.add_error('ad', 'Bu senaryoda aynı adlı bir karakter zaten var.')
        return temiz


class KarakterNotuFormu(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = KarakterNotu
        fields = ['baslik', 'icerik', 'paylasimli']
        widgets = {
            'icerik': forms.Textarea(attrs={
                'rows': 4,
                'placeholder': 'Karakter motivasyonu, sahne notları, replik yorumları...',
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._bootstrap_uygula()


class DuyuruFormu(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Duyuru
        fields = ['baslik', 'icerik']
        widgets = {'icerik': forms.Textarea(attrs={'rows': 5})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._bootstrap_uygula()


class GorevFormu(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Gorev
        fields = ['baslik', 'kategori', 'atanan', 'son_tarih', 'senaryo', 'durum', 'aciklama']
        widgets = {
            'son_tarih': forms.DateInput(attrs={'type': 'date'}, format='%Y-%m-%d'),
            'aciklama': forms.Textarea(attrs={'rows': 3}),
        }

    def __init__(self, *args, topluluk, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['son_tarih'].input_formats = ['%Y-%m-%d']
        self.fields['atanan'].queryset = _uyeler(topluluk)
        self.fields['atanan'].label_from_instance = uye_etiketi
        self.fields['atanan'].required = False
        self.fields['senaryo'].queryset = topluluk.senaryolar.all()
        self.fields['senaryo'].required = False
        self._bootstrap_uygula()
