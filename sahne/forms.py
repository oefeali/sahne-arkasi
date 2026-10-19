"""SAHNE ARKASI — formlar."""
from datetime import timedelta

from django import forms
from django.conf import settings
from django.contrib.admin.forms import AdminAuthenticationForm
from django.contrib.auth.forms import (
    AuthenticationForm,
    PasswordChangeForm,
    PasswordResetForm,
    SetPasswordForm,
    UserCreationForm,
)
from django.contrib.auth.models import User
from django.core.validators import MaxLengthValidator, RegexValidator
from django.db import transaction
from django.utils import timezone

from . import throttle
from .cakisma import cakismalari_bul
from .models import (
    Duyuru,
    Gorev,
    Karakter,
    KarakterNotu,
    Mesaj,
    Profil,
    Prova,
    Senaryo,
    Topluluk,
    Uyelik,
    Yoklama,
)
from .replikler import konusmaci_eslesiyor_mu, sahnelere_ayir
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


def _metin_siniri(form, **sinirlar):
    """Sınırsız metin alanlarına üst sınır koyar (depolama ve CPU kötüye kullanımına karşı)."""
    for ad, sinir in sinirlar.items():
        alan = form.fields.get(ad)
        if alan is not None:
            alan.validators.append(MaxLengthValidator(sinir))
            alan.widget.attrs['maxlength'] = str(sinir)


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

    ad_soyad = forms.CharField(
        label='Ad Soyad', max_length=150, widget=forms.TextInput(attrs={'autocomplete': 'name'})
    )
    email = forms.EmailField(
        label='E-posta', widget=forms.EmailInput(attrs={'autocomplete': 'email'}),
        help_text='Parola sıfırlama ve prova hatırlatmaları için kullanılır.',
    )

    class Meta:
        model = User
        fields = ['username', 'ad_soyad', 'email', 'password1', 'password2']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._bootstrap_uygula()

    def clean_username(self):
        kadi = super().clean_username()
        # Salt okunur ziyaretçi hesabının adı (büyük/küçük harf farkı dahil) kapılamaz
        if kadi and kadi.casefold() == settings.SA_ZIYARETCI_KULLANICI.casefold():
            raise forms.ValidationError('Bu kullanıcı adı ayrılmıştır; lütfen başka bir ad seçin.')
        return kadi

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


class KabaKuvvetKorumasi:
    """
    Giriş formlarına kaba kuvvet kilidi ekler (site girişi ve yönetim paneli ortak kullanır).

    İki bağımsız sınır vardır:
    - IP + kullanıcı adı başına ``SA_GIRIS_MAKS_DENEME`` hata → o IP'den o hesaba kilit.
    - Yalnızca kullanıcı adı başına ``SA_GIRIS_KULLANICI_MAKS`` hata → IP'den bağımsız kilit;
      her istekte farklı IP kullanan (sahte başlık, botnet) saldırganı durdurur.
    Kilitliyken doğru parola bile kabul edilmez.
    """

    def clean(self):
        kadi = self.data.get('username', '')
        ip = throttle.istemci_ip(self.request) if self.request else ''
        if (
            throttle.kilitli_mi('giris', ip, kadi)
            or throttle.kilitli_mi('giris-kullanici', kadi, maks=settings.SA_GIRIS_KULLANICI_MAKS)
        ):
            raise forms.ValidationError(
                'Çok fazla hatalı deneme yaptınız. Lütfen biraz bekleyip tekrar deneyin.',
                code='kilitli',
            )
        try:
            temiz = super().clean()
        except forms.ValidationError:
            throttle.hata_kaydet('giris', ip, kadi)
            throttle.hata_kaydet('giris-kullanici', kadi)
            raise
        throttle.sifirla('giris', ip, kadi)
        throttle.sifirla('giris-kullanici', kadi)
        return temiz


class GirisFormu(BootstrapFormMixin, KabaKuvvetKorumasi, AuthenticationForm):
    """Giriş formu + kaba kuvvet koruması."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._bootstrap_uygula()
        self.fields['username'].label = 'Kullanıcı Adı'
        self.fields['password'].label = 'Parola'


class YonetimGirisFormu(KabaKuvvetKorumasi, AdminAuthenticationForm):
    """Django yönetim paneli girişi: site girişiyle aynı kaba kuvvet koruması."""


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
        widgets = {
            'first_name': forms.TextInput(attrs={'autocomplete': 'given-name'}),
            'last_name': forms.TextInput(attrs={'autocomplete': 'family-name'}),
            'email': forms.EmailInput(attrs={'autocomplete': 'email'}),
        }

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
        widgets = {
            'sahne_adi': forms.TextInput(attrs={'autocomplete': 'nickname'}),
            'biyografi': forms.Textarea(attrs={'rows': 4}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        _metin_siniri(self, biyografi=5000)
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
        _metin_siniri(self, aciklama=2000)
        self._bootstrap_uygula()


class ToplulukKatilFormu(BootstrapFormMixin, forms.Form):
    kod = forms.CharField(
        label='Davet kodu', max_length=20,
        widget=forms.TextInput(attrs={
            'placeholder': 'ör. K7QM2XPD', 'autocomplete': 'off',
            'autocapitalize': 'characters', 'spellcheck': 'false', 'enterkeyhint': 'go',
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
        # Metin sınırı: çok büyük metinler diff/replik işlemlerini ve depolamayı kötüye kullandırır
        _metin_siniri(self, icerik=settings.SA_MAKS_METIN_KARAKTER, ozet=5000)
        self._bootstrap_uygula()


# ---------------------------------------------------------------------------
# Prova + yoklama
# ---------------------------------------------------------------------------
class ProvaFormu(BootstrapFormMixin, forms.ModelForm):
    tekrar_hafta = forms.IntegerField(
        label='Haftalık tekrar', min_value=0, max_value=12, initial=0, required=False,
        widget=forms.NumberInput(attrs={'inputmode': 'numeric'}),
        help_text='Aynı prova, kaç hafta daha aynı gün ve saatte tekrarlansın? (0 = tek seferlik)',
    )
    cakismayi_yoksay = forms.BooleanField(
        label='Çakışmalara rağmen kaydet', required=False,
    )

    class Meta:
        model = Prova
        fields = [
            'baslik', 'tarih', 'saat', 'bitis_saati', 'yer',
            'senaryo', 'sahne', 'katilimcilar', 'aciklama',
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
        _metin_siniri(self, aciklama=5000)
        self._bootstrap_uygula()

    def sahne_verisi(self):
        """
        Kadro önerisi (GR-01): {senaryo_id: [{baslik, oyuncular, oyuncusuz}]}.

        `oyuncular`: sahnede konuşan karakterleri canlandıran ve bu formda
        seçilebilen üyeler; `oyuncusuz`: oyuncusu atanmamış karakterler ve
        karakter kaydı olmayan konuşmacılar. Yalnızca etkin topluluğun verisi.
        """
        secilebilir = set(self.fields['katilimcilar'].queryset.values_list('pk', flat=True))
        veri = {}
        for senaryo in self.topluluk.senaryolar.exclude(icerik='').prefetch_related('karakterler'):
            karakterler = list(senaryo.karakterler.all())
            sahneler = []
            for baslik, konusmacilar in sahnelere_ayir(senaryo.icerik):
                oyuncular, oyuncusuz = [], []
                for konusmaci in konusmacilar:
                    eslesen = [k for k in karakterler if konusmaci_eslesiyor_mu(konusmaci, k.ad)]
                    if not eslesen:
                        oyuncusuz.append(konusmaci)
                    for k in eslesen:
                        if k.oyuncu_id is None:
                            oyuncusuz.append(k.ad)
                        elif k.oyuncu_id in secilebilir:
                            oyuncular.append(k.oyuncu_id)
                sahneler.append({
                    'baslik': baslik,
                    'oyuncular': list(dict.fromkeys(oyuncular)),
                    'oyuncusuz': list(dict.fromkeys(oyuncusuz)),
                })
            if sahneler:
                veri[senaryo.pk] = sahneler
        return veri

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
        _metin_siniri(self, aciklama=5000)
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
        _metin_siniri(self, icerik=10000)
        self._bootstrap_uygula()


class DuyuruFormu(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Duyuru
        fields = ['baslik', 'icerik']
        widgets = {'icerik': forms.Textarea(attrs={'rows': 5})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        _metin_siniri(self, icerik=10000)
        self._bootstrap_uygula()


class MesajFormu(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Mesaj
        fields = ['metin']
        labels = {'metin': 'Mesajın'}
        widgets = {'metin': forms.Textarea(attrs={'rows': 2, 'placeholder': 'Ekibe bir şey yaz…'})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._bootstrap_uygula()



class BildirimAbonelikFormu(forms.Form):
    """Tarayıcının PushSubscription'ı; adres yalnızca bilinen bir push servisi olabilir (sunucu oraya istek atar)."""

    base64url = RegexValidator(r'^[A-Za-z0-9_-]+={0,2}$', 'Geçersiz anahtar.')
    endpoint = forms.URLField(max_length=500, assume_scheme='https')
    p256dh = forms.CharField(max_length=100, validators=[base64url])
    auth = forms.CharField(max_length=50, validators=[base64url])

    def clean_endpoint(self):
        from .bildirim import push_adresi_mi  # döngüsel içe aktarmayı önler (bildirim → models)
        adres = self.cleaned_data['endpoint']
        if not push_adresi_mi(adres):
            raise forms.ValidationError('Bilinen bir bildirim servisi değil.')
        return adres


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
        _metin_siniri(self, aciklama=5000)
        self._bootstrap_uygula()
