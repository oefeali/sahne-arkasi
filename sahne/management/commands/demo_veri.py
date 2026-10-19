"""
Kurgusal bir örnek topluluk (“Kandil Sahne Topluluğu”) oluşturur:
  2 yönetmen, 2 teknik ekip üyesi, 10 oyuncu; 3 özgün kısa oyun, karakter notları,
  provalar (yoklama yanıtlarıyla), duyurular, görevler ve senaryo sürümleri.

Kullanım:
    python manage.py demo_veri                       # rastgele parola üretir ve yazdırır
    python manage.py demo_veri --parola sahne-demo   # sabit parola
    python manage.py demo_veri --yonetici            # 'deniz' hesabını süper yönetici yapar

GÜVENLİK: Bu komut herkesçe bilinen/yazdırılan parolalı hesaplar oluşturur; bu
yüzden `DEBUG=False` iken varsayılan olarak REDDEDİLİR. Herkese açık bir demo
sitesi için bilinçli olarak `--zorla` ve `DEMO_PAROLA` ortam değişkeni kullanın.
"""
import os
import secrets
from datetime import time, timedelta

from django.conf import settings
from django.contrib.auth.models import User
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from sahne import demo_icerik as veri
from sahne.models import (
    Duyuru,
    Gorev,
    Karakter,
    KarakterNotu,
    Mesaj,
    Prova,
    Senaryo,
    SenaryoSurum,
    Topluluk,
    Uyelik,
    Yoklama,
)


class Command(BaseCommand):
    help = 'Kurgusal bir örnek topluluk ve demo verisi oluşturur (yeniden çalıştırılabilir).'

    def add_arguments(self, parser):
        parser.add_argument(
            '--parola', default=os.environ.get('DEMO_PAROLA'),
            help='Tüm demo hesaplarının parolası (varsayılan: DEMO_PAROLA veya rastgele).',
        )
        parser.add_argument(
            '--yonetici', action='store_true',
            help="'deniz' hesabını Django yönetim paneli için süper yönetici yapar.",
        )
        parser.add_argument(
            '--zorla', action='store_true',
            help='DEBUG kapalıyken de çalıştır (herkese açık demo siteleri için).',
        )

    def handle(self, *args, **opts):
        if not settings.DEBUG and not opts['zorla']:
            raise CommandError(
                'demo_veri yalnızca DEBUG açıkken çalışır; canlı ortamda bilinçli olarak '
                'çalıştırmak için --zorla verin.'
            )
        parola = opts['parola'] or secrets.token_urlsafe(9)

        with transaction.atomic():
            topluluk = self._topluluk()
            kullanicilar = self._kullanicilar(topluluk, parola, opts['yonetici'])
            self._ziyaretci(topluluk)
            senaryolar = self._senaryolar(topluluk, kullanicilar)
            karakterler = self._karakterler(senaryolar, kullanicilar)
            self._notlar(karakterler, kullanicilar)
            provalar = self._provalar(topluluk, senaryolar, kullanicilar)
            self._yoklamalar(provalar, kullanicilar)
            self._duyurular(topluluk, kullanicilar)
            self._gorevler(topluluk, senaryolar, kullanicilar)
            self._sohbet(topluluk, kullanicilar)

        self.stdout.write(self.style.SUCCESS(f'\nDemo verisi hazır: “{veri.TOPLULUK_AD}”'))
        self.stdout.write(
            f'  {len(veri.YONETMENLER)} yönetmen · {len(veri.TEKNIK_EKIP)} teknik · '
            f'{len(veri.OYUNCULAR)} oyuncu · {len(veri.SENARYOLAR)} oyun'
        )
        self.stdout.write(f'  Tüm demo hesaplarının parolası: {parola}')
        self.stdout.write('  Yönetmen : deniz   Oyuncu : aylin   Teknik : tuna')
        if opts['yonetici']:
            self.stdout.write('  Yönetim paneli (/yonetim/): deniz')

    # ------------------------------------------------------------------
    def _topluluk(self):
        topluluk, _ = Topluluk.objects.get_or_create(
            ad=veri.TOPLULUK_AD, defaults={'aciklama': veri.TOPLULUK_ACIKLAMA}
        )
        return topluluk

    def _kullanicilar(self, topluluk, parola, yonetici):
        gruplar = [
            (veri.YONETMENLER, Uyelik.YONETMEN),
            (veri.TEKNIK_EKIP, Uyelik.TEKNIK),
            (veri.OYUNCULAR, Uyelik.OYUNCU),
        ]
        sonuc = {}
        for liste, rol in gruplar:
            for kadi, ad, soyad in liste:
                kullanici, _ = User.objects.get_or_create(username=kadi)
                kullanici.first_name, kullanici.last_name = ad, soyad
                kullanici.email = f'{kadi}@ornek.test'
                kullanici.set_password(parola)
                if kadi == 'deniz':
                    kullanici.is_staff = kullanici.is_superuser = yonetici
                kullanici.save()
                kullanici.profil.sahne_adi = f'{ad} {soyad}'
                kullanici.profil.save()
                Uyelik.objects.update_or_create(
                    kullanici=kullanici, topluluk=topluluk, defaults={'rol': rol}
                )
                sonuc[kadi] = kullanici
        return sonuc

    def _ziyaretci(self, topluluk):
        """Parolasız ziyaretçi hesabı: yalnızca ziyaretçi düğmesiyle girilebilir, salt okunurdur."""
        kadi, ad, soyad = veri.ZIYARETCI
        kullanici, _ = User.objects.get_or_create(username=kadi)
        kullanici.first_name, kullanici.last_name = ad, soyad
        kullanici.email = f'{kadi}@ornek.test'
        kullanici.is_staff = kullanici.is_superuser = False
        kullanici.set_unusable_password()
        kullanici.save()
        kullanici.profil.sahne_adi = f'{ad} {soyad}'
        kullanici.profil.save()
        # Yönetmen görünümünü gezebilsin; yazma işlemleri ara katmanda engellenir
        Uyelik.objects.update_or_create(kullanici=kullanici, topluluk=topluluk, defaults={'rol': Uyelik.YONETMEN})

    def _senaryolar(self, topluluk, kullanicilar):
        deniz = kullanicilar['deniz']
        sonuc = {}
        for veri_s in veri.SENARYOLAR:
            senaryo, _ = Senaryo.objects.update_or_create(
                topluluk=topluluk, baslik=veri_s['baslik'],
                defaults={
                    'ozet': veri_s['ozet'], 'versiyon': veri_s['versiyon'],
                    'icerik': veri_s['icerik'], 'yukleyen': deniz,
                },
            )
            sonuc[veri_s['baslik']] = senaryo
            if senaryo.surumler.exists():
                continue
            if veri_s['baslik'] == 'Son Perde Öncesi':
                # Sürüm geçmişi / diff gösterimi için eski bir taslak
                taslak = veri_s['icerik'].split('\n1. PERDE — 2. SAHNE')[0].replace(
                    'Kırk dakika! Kırk dakikamız var', 'Yirmi dakika! Yirmi dakikamız var'
                )
                SenaryoSurum.objects.create(
                    senaryo=senaryo, versiyon='1.0', icerik=taslak,
                    degisiklik_notu='İlk taslak (yalnızca 1. sahne)', olusturan=deniz,
                )
                SenaryoSurum.objects.create(
                    senaryo=senaryo, versiyon='1.1', icerik=senaryo.icerik,
                    degisiklik_notu='2. sahne eklendi; süre yirmiden kırk dakikaya çıkarıldı',
                    olusturan=deniz,
                )
            else:
                SenaryoSurum.objects.create(
                    senaryo=senaryo, versiyon=senaryo.versiyon, icerik=senaryo.icerik,
                    degisiklik_notu='İlk sürüm', olusturan=deniz,
                )
        return sonuc

    def _karakterler(self, senaryolar, kullanicilar):
        atamalar = {(s, k): o for s, k, o in veri.ROL_DAGILIMI}
        sonuc = {}
        for veri_s in veri.SENARYOLAR:
            senaryo = senaryolar[veri_s['baslik']]
            for ad, kume, aciklama in veri_s['karakterler']:
                oyuncu_adi = atamalar.get((veri_s['baslik'], ad))
                karakter, _ = Karakter.objects.update_or_create(
                    senaryo=senaryo, ad=ad,
                    defaults={
                        'grup': kume, 'aciklama': aciklama,
                        'oyuncu': kullanicilar.get(oyuncu_adi) if oyuncu_adi else None,
                    },
                )
                sonuc[(veri_s['baslik'], ad)] = karakter
        return sonuc

    def _notlar(self, karakterler, kullanicilar):
        for senaryo, karakter, yazar, baslik, icerik, paylasimli in veri.KARAKTER_NOTLARI:
            KarakterNotu.objects.get_or_create(
                karakter=karakterler[(senaryo, karakter)], yazar=kullanicilar[yazar],
                baslik=baslik,
                defaults={'icerik': icerik, 'paylasimli': paylasimli},
            )

    def _provalar(self, topluluk, senaryolar, kullanicilar):
        deniz = kullanicilar['deniz']
        bugun = timezone.localdate()
        # (başlık, bugünden gün farkı, başlangıç, bitiş, yer, senaryo, katılımcılar)
        tanim = [
            ('Genel prova (tüm kadro)', -5, time(20, 0), time(22, 30), 'Ana Sahne',
             'Son Perde Öncesi', ['aylin', 'bora', 'doruk', 'cansu', 'tuna', 'ilayda']),
            ('Son Perde Öncesi — sahne 1 çalışması', 1, time(19, 0), time(21, 0), 'Ana Sahne',
             'Son Perde Öncesi', ['aylin', 'bora', 'doruk', 'cansu']),
            ('Fener Bekçisi — mektup sahnesi', 2, time(18, 30), time(20, 0), 'Stüdyo B',
             'Fener Bekçisi', ['hakan', 'ece', 'firat']),
            ('Kırk Pencereli Ev — masa başı okuma', 4, time(17, 0), time(19, 0), 'Stüdyo A',
             'Kırk Pencereli Ev', ['kerem', 'gamze', 'isil', 'ece']),
            ('Işık ve ses provası', 6, time(20, 0), time(22, 0), 'Ana Sahne',
             'Son Perde Öncesi', ['tuna', 'ilayda', 'aylin', 'bora', 'doruk']),
            ('Son Perde Öncesi — sahne 2 çalışması', 8, time(19, 0), time(21, 0), 'Ana Sahne',
             'Son Perde Öncesi', ['aylin', 'bora', 'doruk', 'cansu']),
            ('Fener Bekçisi — final sahnesi', 10, time(18, 30), time(20, 30), 'Stüdyo B',
             'Fener Bekçisi', ['hakan', 'ece', 'firat', 'tuna']),
        ]
        # Sahne çalışmalarının çalışılacak sahnesi (senaryodaki başlıkla birebir)
        sahneler = {
            'Son Perde Öncesi — sahne 1 çalışması': '1. PERDE — 1. SAHNE',
            'Son Perde Öncesi — sahne 2 çalışması': '1. PERDE — 2. SAHNE',
            'Fener Bekçisi — mektup sahnesi': '1. PERDE — 1. SAHNE',
            'Fener Bekçisi — final sahnesi': '1. PERDE — 2. SAHNE',
        }
        sonuc = []
        for baslik, fark, baslangic, bitis, yer, sen, katilimcilar in tanim:
            prova, yeni = Prova.objects.get_or_create(
                topluluk=topluluk, baslik=baslik, tarih=bugun + timedelta(days=fark),
                defaults={
                    'saat': baslangic, 'bitis_saati': bitis, 'yer': yer,
                    'senaryo': senaryolar[sen], 'sahne': sahneler.get(baslik, ''), 'olusturan': deniz,
                    'aciklama': 'Lütfen metinlerinizle ve zamanında gelin.',
                },
            )
            if yeni:
                prova.katilimcilar.set([kullanicilar[k] for k in katilimcilar])
            sonuc.append(prova)
        return sonuc

    def _yoklamalar(self, provalar, kullanicilar):
        # Yaklaşan ilk provalar için karışık yanıtlar; bazıları henüz yanıtsız
        ornek = {
            1: [('aylin', 'evet', ''), ('bora', 'evet', ''),
                ('doruk', 'hayir', 'Sınavım var, üzgünüm'), ('cansu', 'belki', '19:30\'da yetişirim')],
            2: [('hakan', 'evet', ''), ('ece', 'evet', '')],
            4: [('kerem', 'evet', '')],
        }
        for indeks, yanitlar in ornek.items():
            for kadi, durum, not_metni in yanitlar:
                Yoklama.objects.update_or_create(
                    prova=provalar[indeks], kullanici=kullanicilar[kadi],
                    defaults={'durum': durum, 'not_metni': not_metni},
                )

    def _duyurular(self, topluluk, kullanicilar):
        for yazar, baslik, icerik in veri.DUYURULAR:
            Duyuru.objects.get_or_create(
                topluluk=topluluk, baslik=baslik,
                defaults={'icerik': icerik, 'yayinlayan': kullanicilar[yazar]},
            )

    def _gorevler(self, topluluk, senaryolar, kullanicilar):
        bugun = timezone.localdate()
        for baslik, kategori, durum, sorumlu, gun, senaryo in veri.GOREVLER:
            Gorev.objects.get_or_create(
                topluluk=topluluk, baslik=baslik,
                defaults={
                    'kategori': kategori, 'durum': durum,
                    'atanan': kullanicilar[sorumlu],
                    'son_tarih': bugun + timedelta(days=gun),
                    'senaryo': senaryolar.get(senaryo) if senaryo else None,
                    'olusturan': kullanicilar['deniz'],
                },
            )

    def _sohbet(self, topluluk, kullanicilar):
        for yazar, metin in veri.SOHBET:
            Mesaj.objects.get_or_create(topluluk=topluluk, yazar=kullanicilar[yazar], metin=metin)
