"""Dağıtım ayarları: Render'da veritabanı servisi olmadan (geçici SQLite) çalışabilme."""
import json
import os
import subprocess
import sys
from pathlib import Path

from django.contrib.auth.models import User
from django.core.management import call_command
from django.urls import reverse

from sahne.models import Profil

KOD = (
    'import json; from sahne_arkasi.settings import base; '
    "d = base.DATABASES['default']; "
    "print(json.dumps({'motor': d['ENGINE'], 'ad': str(d['NAME']), 'gecici': base.SA_GECICI_VERI}))"
)


def ayarlar(**ortam):
    """Ayar modülünü temiz bir süreçte, verilen ortam değişkenleriyle içe aktarır."""
    env = {k: v for k, v in os.environ.items() if k not in ('RENDER', 'DATABASE_URL', 'SA_DB_YOLU', 'SA_GECICI_VERI')}
    env.update(ortam)
    cikti = subprocess.run(
        [sys.executable, '-c', KOD], env=env, capture_output=True, text=True, check=True,
    ).stdout
    return json.loads(cikti.strip().splitlines()[-1])


class TestVeritabaniSecimi:
    def test_render_ve_veritabani_url_yoksa_gecici_sqlite(self):
        sonuc = ayarlar(RENDER='true', DATABASE_URL='')
        assert sonuc['motor'].endswith('sqlite3')
        assert sonuc['ad'] == '/tmp/sahne-arkasi.sqlite3'
        assert sonuc['gecici'] is True

    def test_veritabani_url_verilirse_postgresql_ve_kalici(self):
        sonuc = ayarlar(RENDER='true', DATABASE_URL='postgres://u:p@sunucu.example:5432/sahne')
        assert sonuc['motor'].endswith('postgresql')
        assert sonuc['gecici'] is False

    def test_render_disinda_yerel_dosya_ve_kalici(self):
        sonuc = ayarlar(DATABASE_URL='')
        assert sonuc['ad'].endswith('db.sqlite3') and not sonuc['ad'].startswith('/tmp')
        assert sonuc['gecici'] is False

    def test_acik_sa_db_yolu_her_zaman_kazanir(self):
        assert ayarlar(RENDER='true', DATABASE_URL='', SA_DB_YOLU='/veri/x.sqlite3')['ad'] == '/veri/x.sqlite3'

    def test_gecici_veri_uyarisi_elle_kapatilabilir(self):
        assert ayarlar(RENDER='true', DATABASE_URL='', SA_GECICI_VERI='0')['gecici'] is False


class TestKayitSayfasiUyarisi:
    def test_gecici_veride_uyari_gorunur(self, client, db, settings):
        settings.SA_GECICI_VERI = True
        html = client.get(reverse('sahne:kayit')).content.decode()
        assert 'Bu bir demo sitesidir' in html and 'silinir' in html

    def test_kalici_veride_uyari_yok(self, client, db, settings):
        settings.SA_GECICI_VERI = False
        assert 'Bu bir demo sitesidir' not in client.get(reverse('sahne:kayit')).content.decode()


def test_veri_dumpdata_loaddata_ile_tasinabilir(db, tmp_path):
    """Başka bir veritabanına taşıma (ör. Render → Neon): profil sinyali yüklemeyi bozmamalı."""
    User.objects.create_user('tasinan', 'tasinan@ornek.test', 'x-parola-12345')
    yedek = tmp_path / 'yedek.json'
    call_command('dumpdata', '--natural-foreign', '--natural-primary', '-e', 'contenttypes',
                 '-e', 'auth.permission', '-e', 'admin.logentry', '-e', 'sessions', '-o', str(yedek))
    User.objects.all().delete()
    call_command('loaddata', str(yedek))
    assert Profil.objects.filter(kullanici__username='tasinan').count() == 1


def test_render_blueprint_veritabani_servisi_icermez():
    """Ücretsiz Render PostgreSQL süre dolunca silinir; blueprint buna bağımlı olmamalı."""
    metin = (Path(__file__).resolve().parent.parent / 'render.yaml').read_text(encoding='utf-8')
    govde = '\n'.join(s for s in metin.splitlines() if not s.lstrip().startswith('#'))
    assert 'databases:' not in govde and 'fromDatabase' not in govde
    assert 'SA_DB_YOLU' in govde and 'DEMO_PAROLA' in govde
