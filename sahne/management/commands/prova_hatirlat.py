"""
Yaklaşan provalar için katılımcılara e-posta ve (açtıkları cihazlara) bildirim hatırlatması gönderir.

Kullanım:
    python manage.py prova_hatirlat              # önümüzdeki 24 saat
    python manage.py prova_hatirlat --saat 48    # önümüzdeki 48 saat
    python manage.py prova_hatirlat --dry-run    # göndermeden neyin gideceğini göster

Her katılımcıya AYRI bir e-posta gider (adresler birbirine görünmez); bildirim açtığı
cihazlara Web Push da gider. Gönderim `Hatirlatma` tablosuna kaydedilir; komut art arda
çalıştırılsa da kimse aynı prova için ikinci kez hatırlatma almaz. Saatlik bir zamanlanmış görev (cron,
Windows Görev Zamanlayıcı, Render Cron Job) ile çalıştırılması önerilir.
"""
import logging
from datetime import timedelta

from django.conf import settings
from django.core.mail import EmailMessage, get_connection
from django.core.management.base import BaseCommand
from django.utils import timezone

from sahne import bildirim
from sahne.models import Hatirlatma, Prova

logger = logging.getLogger(__name__)


def eposta_metni(prova):
    satirlar = [
        'Merhaba,',
        '',
        'Yaklaşan provanı hatırlatmak isteriz:',
        '',
        f'  Prova : {prova.baslik}',
        f'  Tarih : {prova.tarih:%d.%m.%Y} · {prova.saat:%H:%M}'
        + (f'–{prova.bitis_saati:%H:%M}' if prova.bitis_saati else ''),
        f'  Yer   : {prova.yer or "Belirtilmedi"}',
    ]
    if prova.senaryo:
        satirlar.append(f'  Oyun  : {prova.senaryo.baslik}')
    satirlar += [
        '',
        'Katılıp katılamayacağını aşağıdaki bağlantıdan bildirebilirsin:',
        f'{settings.SITE_URL}{prova.get_absolute_url()}',
        '',
        f'— {settings.SITE_ADI}',
    ]
    return '\n'.join(satirlar)


class Command(BaseCommand):
    help = 'Yaklaşan provalar için katılımcılara (mükerrersiz) e-posta ve bildirim hatırlatması gönderir.'

    def add_arguments(self, parser):
        parser.add_argument(
            '--saat', type=int, default=24,
            help='Başlamasına kaç saat kalan provalar hatırlatılsın (varsayılan: 24).',
        )
        parser.add_argument(
            '--dry-run', action='store_true',
            help='E-posta göndermeden yalnızca ne yapılacağını yazdırır.',
        )

    def handle(self, *args, **options):
        saat, deneme = options['saat'], options['dry_run']
        simdi = timezone.now()
        son = simdi + timedelta(hours=saat)
        bugun = timezone.localdate()

        adaylar = (
            Prova.objects.filter(
                tarih__range=(bugun, bugun + timedelta(days=saat // 24 + 1))
            )
            .select_related('senaryo')
            .prefetch_related('katilimcilar', 'hatirlatmalar')
            .order_by('tarih', 'saat')
        )
        provalar = [p for p in adaylar if simdi < p.baslangic <= son]
        if not provalar:
            self.stdout.write('Hatırlatılacak yaklaşan prova yok.')
            return

        baglanti = None if deneme else get_connection()
        gonderilen = atlanan = hatali = 0
        for prova in provalar:
            zaten = {h.kullanici_id for h in prova.hatirlatmalar.all()}
            # Başlıktaki satır sonu karakterleri e-posta başlığını bozar (ve enjekte edilebilir)
            konu = ' '.join(f'[{settings.SITE_ADI}] Yaklaşan prova: {prova.baslik}'.split())
            metin = eposta_metni(prova)
            bildirim_govdesi = ' · '.join(filter(None, [
                f'{prova.tarih:%d.%m} {prova.saat:%H:%M}', prova.yer, prova.senaryo and prova.senaryo.baslik,
            ]))
            for kisi in prova.katilimcilar.all():
                if kisi.pk in zaten:
                    atlanan += 1
                    continue
                if deneme:
                    self.stdout.write(f'  [dry-run] {kisi.email or kisi.username} ← {prova.baslik}')
                    gonderilen += 1
                    continue
                ulasti = bildirim.gonder(
                    [kisi], f'Yaklaşan prova: {prova.baslik}', bildirim_govdesi, prova.get_absolute_url(),
                    etiket=f'prova-{prova.pk}',
                ) > 0
                if kisi.email:
                    try:
                        EmailMessage(konu, metin, to=[kisi.email], connection=baglanti).send()
                        ulasti = True
                    except Exception:
                        logger.exception('Hatırlatma gönderilemedi: %s → %s', prova.pk, kisi.pk)
                        hatali += 1
                if not ulasti:
                    if not kisi.email:   # e-postası yok, bildirimi de açık değil
                        atlanan += 1
                    continue
                Hatirlatma.objects.get_or_create(prova=prova, kullanici=kisi)
                gonderilen += 1

        self.stdout.write(self.style.SUCCESS(
            f'{len(provalar)} prova tarandı: {gonderilen} kişiye hatırlatma '
            f'{"planlandı" if deneme else "gönderildi"}, '
            f'{atlanan} alıcı atlandı (ulaşılacak yolu yok veya daha önce hatırlatıldı), {hatali} hata.'
        ))
