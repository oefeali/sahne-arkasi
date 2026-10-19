"""GR-03: kurulabilir uygulama (PWA) — manifest, simgeler, servis çalışanı, çevrimdışı sayfası."""
import json

from django.conf import settings
from django.contrib.staticfiles import finders
from django.urls import reverse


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
