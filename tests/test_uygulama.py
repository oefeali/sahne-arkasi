"""GR-03: kurulabilir uygulama (PWA) — manifest, simgeler, servis çalışanı, çevrimdışı sayfası."""
import json

from django.conf import settings
from django.contrib.staticfiles import finders
from django.urls import reverse

from sahne.models import Mesaj
from tests.conftest import istemci


def manifest(client):
    yanit = client.get('/manifest.webmanifest')
    assert yanit.status_code == 200
    assert yanit['Content-Type'].startswith('application/manifest+json')
    return json.loads(yanit.content)


class TestManifest:
    def test_kurulabilirlik_alanlari(self, client):
        m = manifest(client)
        assert m['display'] == 'standalone' and m['start_url'] == '/' and m['scope'] == '/'
        assert m['name'] == 'Sahne Arkası' and m['theme_color'] == m['background_color']
        assert {'192x192', '512x512'} <= {i['sizes'] for i in m['icons']}
        assert any(i.get('purpose') == 'maskable' for i in m['icons'])

    def test_kisayollar_ve_uygulama_davranisi(self, client):
        m = manifest(client)
        hedefler = {k['url'] for k in m['shortcuts']}
        assert hedefler == {reverse('sahne:prova_takvim'), reverse('sahne:prova_listesi'), reverse('sahne:sohbet')}
        for k in m['shortcuts']:
            assert k['name'] and k['short_name'] and k['icons'][0]['sizes'] == '192x192'
        assert m['display_override'] == ['standalone', 'minimal-ui']
        assert m['launch_handler'] == {'client_mode': 'navigate-existing'}
        assert 'productivity' in m['categories']

    def test_simge_dosyalari_var(self, client):
        for simge in manifest(client)['icons']:
            assert finders.find(simge['src'].removeprefix(settings.STATIC_URL)), simge['src']
        assert finders.find('sahne/img/apple-touch-icon.png')

    def test_ekran_goruntuleri(self, client):
        # GR-03 m4 / 1.2: kurulum penceresinde telefon (narrow) ve geniş ekran (wide) görüntüsü
        goruntuler = manifest(client)['screenshots']
        assert {g['form_factor'] for g in goruntuler} == {'narrow', 'wide'}
        for g in goruntuler:
            yol = finders.find(g['src'].removeprefix(settings.STATIC_URL))
            assert yol, g['src']
            with open(yol, 'rb') as f:
                veri = f.read()
            assert len(veri) < 200 * 1024, g['src']
            # WebP (VP8X başlığı): tuval genişliği - 1 ve yüksekliği - 1, 24. bayttan itibaren 3'er bayt
            assert veri[:4] == b'RIFF' and veri[8:16] == b'WEBPVP8X' and g['type'] == 'image/webp'
            genislik, yukseklik = (int.from_bytes(veri[i:i + 3], 'little') + 1 for i in (24, 27))
            assert g['sizes'] == f'{genislik}x{yukseklik}' and g['label']

    def test_sayfalar_manifeste_ve_ios_simgesine_baglanir(self, client, oyuncu_c):
        for c, ad in [(client, 'sahne:anasayfa'), (oyuncu_c, 'sahne:dashboard')]:
            govde = c.get(reverse(ad)).content.decode()
            assert f'rel="manifest" href="{reverse("sahne:manifest")}"' in govde
            assert 'rel="apple-touch-icon"' in govde and 'id="uygulamaYukle"' in govde


class TestServisCalisani:
    def test_kok_dizinden_onbelleksiz_js_olarak_sunulur(self, client):
        yanit = client.get('/sw.js')
        assert yanit.status_code == 200
        assert yanit['Content-Type'].startswith('application/javascript')
        assert 'no-cache' in yanit['Cache-Control']
        govde = yanit.content.decode()
        assert reverse('sahne:cevrimdisi') in govde and settings.STATIC_URL in govde

    def test_surum_on_yukleme_listesinden_turetilir(self, client, settings):
        once = client.get('/sw.js').content
        settings.STATIC_URL = '/baska-statik/'
        assert client.get('/sw.js').content != once

    def test_oturumdan_bagimsizdir(self, client, oyuncu_c):
        assert client.get('/sw.js').content == oyuncu_c.get('/sw.js').content


class TestCevrimdisi:
    def test_herkese_acik_ve_kisisel_veri_icermez(self, client, yonetmen_c, yonetmen, prova):
        assert client.get(reverse('sahne:cevrimdisi')).status_code == 200
        govde = yonetmen_c.get(reverse('sahne:cevrimdisi')).content.decode()
        assert 'bağlantı' in govde.lower()
        for kisisel in (yonetmen.username, yonetmen.first_name, prova.baslik, 'Çıkış'):
            assert kisisel not in govde


def alt_sekmeler(c, ad='sahne:dashboard'):
    govde = c.get(reverse(ad)).content.decode()
    if 'aria-label="Alt sekmeler"' not in govde:
        return None
    return govde.split('aria-label="Alt sekmeler"', 1)[1].split('</nav>', 1)[0]


class TestAltSekmeler:
    """GR-03 kilometre taşı 4: telefonda uygulama gibi alt sekme çubuğu."""

    def test_ana_bolumler_tek_dokunusta(self, oyuncu_c):
        cubuk = alt_sekmeler(oyuncu_c)
        for ad in ('sahne:dashboard', 'sahne:prova_takvim', 'sahne:prova_listesi', 'sahne:sohbet'):
            assert f'href="{reverse(ad)}"' in cubuk
        # "Daha fazla" mevcut menüyü açar (satır içi betik yok)
        assert 'data-bs-target="#anaMenu"' in cubuk and 'Daha fazla' in cubuk and 'onclick' not in cubuk

    def test_etkin_sekme_isaretlenir(self, oyuncu_c, prova):
        assert alt_sekmeler(oyuncu_c).count('aria-current="page"') == 1
        cubuk = alt_sekmeler(oyuncu_c, 'sahne:prova_takvim')
        assert f'href="{reverse("sahne:prova_takvim")}" aria-current="page"' in cubuk
        govde = oyuncu_c.get(reverse('sahne:prova_detay', args=[prova.pk])).content.decode()
        assert f'href="{reverse("sahne:prova_listesi")}" aria-current="page"' in govde
        assert 'aria-current' not in alt_sekmeler(oyuncu_c, 'sahne:profil')

    def test_okunmamis_rozeti(self, oyuncu_c, oyuncu2, topluluk):
        assert 'okunmamış mesaj' not in alt_sekmeler(oyuncu_c)
        Mesaj.objects.create(topluluk=topluluk, yazar=oyuncu2, metin='a')
        assert '1<span class="visually-hidden"> okunmamış mesaj</span>' in alt_sekmeler(oyuncu_c)

    def test_toplulugu_olmayana_ve_misafire_yok(self, client, yabanci):
        assert alt_sekmeler(istemci(yabanci), 'sahne:topluluk_baslangic') is None
        assert alt_sekmeler(client, 'sahne:anasayfa') is None

    def test_guvenli_alan_icin_tam_ekran_viewport(self, oyuncu_c, client):
        # iPhone çentiği / ana ekran çubuğu: env(safe-area-inset-*) ancak viewport-fit=cover ile değer alır
        for c, ad in [(oyuncu_c, 'sahne:dashboard'), (client, 'sahne:anasayfa')]:
            assert 'width=device-width, initial-scale=1.0, viewport-fit=cover' in c.get(reverse(ad)).content.decode()


class TestMobilKlavye:
    """GR-03 m4 / 3.3: telefonda doğru klavye, otomatik doldurma ve Enter tuşu etiketi."""

    def test_hesap_formlari_otomatik_doldurma(self, db):
        from sahne.forms import KayitFormu, KullaniciFormu, ProfilFormu

        kayit = KayitFormu().fields
        assert kayit['ad_soyad'].widget.attrs['autocomplete'] == 'name'
        assert kayit['email'].widget.attrs['autocomplete'] == 'email'
        kullanici = KullaniciFormu().fields
        assert kullanici['first_name'].widget.attrs['autocomplete'] == 'given-name'
        assert kullanici['last_name'].widget.attrs['autocomplete'] == 'family-name'
        assert kullanici['email'].widget.attrs['autocomplete'] == 'email'
        assert ProfilFormu().fields['sahne_adi'].widget.attrs['autocomplete'] == 'nickname'

    def test_davet_kodu_buyuk_harf_klavyesi(self):
        from sahne.forms import ToplulukKatilFormu

        attrs = ToplulukKatilFormu().fields['kod'].widget.attrs
        assert attrs['autocapitalize'] == 'characters' and attrs['spellcheck'] == 'false'
        assert attrs['enterkeyhint'] == 'go'

    def test_prova_tekrar_sayisal_klavye(self, topluluk):
        from sahne.forms import ProvaFormu

        assert ProvaFormu(topluluk=topluluk).fields['tekrar_hafta'].widget.attrs['inputmode'] == 'numeric'

    def test_sohbet_dokunmatikte_enter_yeni_satir(self):
        # main.js dokunmatikte Enter'ı yeni satıra bırakır; klavye "Gönder" dememeli
        from sahne.forms import MesajFormu

        assert 'enterkeyhint' not in MesajFormu().fields['metin'].widget.attrs

    def test_giris_sayfasi(self, client, db):
        html = client.get(reverse('sahne:giris')).content.decode()
        assert 'autocapitalize="none"' in html and 'spellcheck="false"' in html
        assert 'enterkeyhint="go"' in html


class TestHareketVeTema:
    """GR-03 m4 / 4.2: azaltılmış hareket tercihi ve karanlık renk düzeni bildirimi."""

    def test_azaltilmis_hareket_sozde_ogeleri_ve_dongu(self):
        with open(finders.find('sahne/css/style.css'), encoding='utf-8') as f:
            css = f.read()
        blok = css.split('@media (prefers-reduced-motion: reduce)', 1)[1].split('\n}', 1)[0]
        assert '*::before' in blok and '*::after' in blok
        assert 'animation-iteration-count: 1 !important' in blok
        assert 'scroll-behavior: auto !important' in blok

    def test_karanlik_renk_duzeni(self, client, db):
        for url in ('/', reverse('sahne:giris')):
            html = client.get(url).content.decode()
            assert '<meta name="color-scheme" content="dark">' in html
            assert '<meta name="theme-color" content="#0c0a0d">' in html


class TestDokunmaVeYazi:
    """GR-03 m4 / 3.2: telefonda iOS yakınlaştırmasın (≥ 16 px alan yazısı) ve dokunma geri bildirimi."""

    def test_kucuk_alanlar_telefonda_16px(self):
        with open(finders.find('sahne/css/style.css'), encoding='utf-8') as f:
            css = f.read()
        blok = css.split('/* iOS yakınlaştırmasın */', 1)[1].split('\n}', 1)[0]
        assert '@media (max-width: 767.98px)' in blok
        assert '.form-control-sm' in blok and '.form-select-sm' in blok and 'font-size: 16px' in blok

    def test_alt_sekme_dokunma_geri_bildirimi(self):
        with open(finders.find('sahne/css/style.css'), encoding='utf-8') as f:
            css = f.read()
        assert '-webkit-tap-highlight-color: transparent' in css
        assert '.sa-alt-sekmeler > a:active' in css


class TestBaglantiGostergesi:
    """GR-03 m4 / 4.1: bağlantı kopunca/gelince ekran okuyucuya da duyurulan durum satırı."""

    def test_canli_bolge_her_sayfada(self, client, oyuncu):
        for c, url in ((client, '/'), (istemci(oyuncu), reverse('sahne:dashboard'))):
            html = c.get(url).content.decode()
            assert '<div id="baglantiDurumu" class="sa-baglanti" role="status" aria-live="polite"></div>' in html

    def test_betik_olaylari_dinler(self):
        with open(finders.find('sahne/js/main.js'), encoding='utf-8') as f:
            js = f.read()
        assert "addEventListener('offline'" in js and "addEventListener('online'" in js
        assert 'Bağlantı yok — sayfalar açılmayabilir' in js and 'Bağlantı geri geldi' in js


class TestKurulumDaveti:
    """GR-03 m4 / 5.1: panelde kapatılabilir kurulum daveti (betik açar; varsayılan gizli)."""

    def test_panelde_gizli_davet_karti(self, oyuncu_c):
        html = oyuncu_c.get(reverse('sahne:dashboard')).content.decode()
        assert 'id="kurulumDaveti"' in html and 'aria-labelledby="kurulumBaslik"' in html
        kart = html.split('id="kurulumDaveti"', 1)[1].split('</section>', 1)[0]
        assert 'id="kurulumKur"' in kart and 'Ana Ekrana Ekle' in kart
        assert 'aria-label="Kurulum davetini kapat"' in kart
        assert 'id="uygulamaYukle"' in html  # alt bilgideki düğme yedek olarak kalır

    def test_betik_istem_ve_hatirlama(self):
        with open(finders.find('sahne/js/main.js'), encoding='utf-8') as f:
            js = f.read()
        assert "getElementById('kurulumDaveti')" in js
        assert "'sa-kurulum-kapatildi'" in js


class TestDokunmaHedefleri:
    """GR-03 m4 / 3.1: telefonda küçük düğmeler, menü öğeleri ve kapat düğmeleri ≥ 44 × 44 px."""

    def test_telefon_kurali(self):
        with open(finders.find('sahne/css/style.css'), encoding='utf-8') as f:
            css = f.read()
        blok = css.split('/* Dokunma hedefleri ≥ 44 px */', 1)[1].split('\n}', 1)[0]
        assert '@media (max-width: 767.98px)' in blok
        # .btn 42.7 px, menü bağlantıları 34 px, alt bilgi 35 px, ziyaretçi şeridi 19 px ölçüldü (375 px tarayıcı denetimi)
        for secici in ('.btn-sm', '.dropdown-item', '.btn-close', '.btn,', '.sa-navbar .nav-link',
                       '.sa-footer a', '.sa-ziyaretci-bar a'):
            assert secici in blok
        assert 'min-height: 44px' in blok


def ust_cubuk(c, ad='sahne:dashboard'):
    """Menü katlanmadan önce görünen başlık: telefonda yalnızca bu kısım görünür."""
    govde = c.get(reverse(ad)).content.decode()
    return govde.split('aria-label="Ana menü"', 1)[1].split('id="anaMenu"', 1)[0]


ZIL = '<span class="visually-hidden">Bildirimler</span>'
KULLANICI = '<span class="visually-hidden">Kullanıcı menüsü</span>'


class TestTelefonBasligi:
    """GR-03 m4 / 2.3: telefonda başlıkta marka + zil + avatar; bölüm listesi "Daha fazla"nın arkasında."""

    def test_zil_ve_avatar_menu_disinda(self, oyuncu_c):
        ust = ust_cubuk(oyuncu_c)
        assert ZIL in ust and KULLANICI in ust
        # Görünen yazı (sayı, baş harfler) adın içinde kalsın diye aria-label yok (WCAG 2.5.3, Lighthouse)
        assert 'aria-label="Bildirimler"' not in ust and 'aria-label="Kullanıcı menüsü"' not in ust
        assert 'sa-topluluk-btn' not in ust and reverse('sahne:senaryo_listesi') not in ust

    def test_ust_menu_dugmesi_yok_daha_fazla_acar(self, oyuncu_c, yabanci):
        # Katlanan menüyü alt çubuktaki "Daha fazla" açar; topluluksuz kullanıcının katlanacak menüsü yok
        assert 'navbar-toggler' not in ust_cubuk(oyuncu_c)
        assert 'data-bs-target="#anaMenu"' in alt_sekmeler(oyuncu_c)
        ust = ust_cubuk(istemci(yabanci), 'sahne:topluluk_baslangic')
        assert 'navbar-toggler' not in ust and KULLANICI in ust

    def test_genis_ekranda_sira_korunur(self, oyuncu_c):
        # Masaüstünde zil + avatar yine en sağda (bölüm listesinden sonra)
        assert 'sa-nav-ikonlar order-xl-last' in ust_cubuk(oyuncu_c)

    def test_dar_telefonda_marka_kuculur(self):
        with open(finders.find('sahne/css/style.css'), encoding='utf-8') as f:
            css = f.read()
        blok = css.split('@media (max-width: 400px) {', 1)[1].split('\n}', 1)[0]
        assert '.sa-navbar .navbar-brand' in blok
        blok = css.split('/* Başlık simgeleri ≥ 44 px', 1)[1].split('\n}', 1)[0]
        assert '.sa-nav-ikonlar' in blok and 'min-height: 44px' in blok

    def test_masaustunde_marka_daralmaz(self):
        # 1280 px'te min-width: 0 markayı "Panel" bağlantısının altına itiyordu: yalnızca menü katlanırken (< xl) geçerli
        with open(finders.find('sahne/css/style.css'), encoding='utf-8') as f:
            css = f.read()
        genel = [s for s in css.splitlines() if not s.startswith(' ') and '.sa-navbar .navbar-brand' in s and 'min-width: 0' in s]
        assert genel == []
        blok = css.split('/* Uygulama başlığı katlanınca marka daralabilir */', 1)[1].split('\n}', 1)[0]
        assert '@media (max-width: 1199.98px)' in blok and '.sa-navbar .navbar-brand { min-width: 0' in blok


class TestAndroidVarlikBaglantilari:
    """GR-03 m2 hazırlığı: Android uygulaması (TWA) siteyle bu dosya üzerinden eşleşir."""

    def baglantilar(self, client):
        yanit = client.get('/.well-known/assetlinks.json')
        assert yanit.status_code == 200 and yanit['Content-Type'] == 'application/json'
        return json.loads(yanit.content)

    def test_ayar_yoksa_bos_liste(self, client):
        assert self.baglantilar(client) == []

    def test_paket_ve_parmak_izi_ayarlaninca_eslesme_bildirilir(self, client, settings):
        settings.SA_ANDROID_PAKET = 'com.ornek.sahne'
        settings.SA_ANDROID_SHA256 = ['AA:BB', 'CC:DD']
        assert self.baglantilar(client) == [{
            'relation': ['delegate_permission/common.handle_all_urls'],
            'target': {'namespace': 'android_app', 'package_name': 'com.ornek.sahne',
                       'sha256_cert_fingerprints': ['AA:BB', 'CC:DD']},
        }]

    def test_parmak_izi_olmadan_eslesme_yok(self, client, settings):
        settings.SA_ANDROID_PAKET = 'com.ornek.sahne'
        settings.SA_ANDROID_SHA256 = []
        assert self.baglantilar(client) == []


class TestYaziTipiKaymasi:
    """GR-03 m4 / 6.1: yazı tipi geç gelince başlık satırları kaymasın (Lighthouse mobil CLS ana sayfada 0,13 ölçüldü)."""

    def test_yedek_yazi_tipi_ayni_genislikte(self):
        with open(finders.find('sahne/css/style.css'), encoding='utf-8') as f:
            css = f.read()
        assert "--sa-display: 'Cormorant Garamond', 'Cormorant Yedek', Georgia, serif;" in css
        # Georgia'nın normal ve kalın kesimi Cormorant'tan farklı genişlikte: iki ayrı yüz, ikisi de ölçekli
        yuzler = [y.split('}', 1)[0] for y in css.split("font-family: 'Cormorant Yedek'")[1:]]
        assert len(yuzler) == 2 and all('size-adjust:' in y and 'local(' in y for y in yuzler)

    def test_baslik_yazi_tipi_once_yuklenir(self, client):
        govde = client.get(reverse('sahne:anasayfa')).content.decode()
        for alt in ('latin', 'latin-ext'):
            dosya = f'cormorant-garamond-{alt}-600.woff2'
            assert finders.find(f'sahne/vendor/fonts/{dosya}')
            assert f'<link rel="preload" href="{settings.STATIC_URL}sahne/vendor/fonts/{dosya}" as="font" type="font/woff2" crossorigin>' in govde
