"""Web Push için yeni bir VAPID anahtar çifti üretir; çıktıyı ortam değişkenlerine (Render → Environment) yapıştırın.

Gizli anahtarı kimseyle paylaşmayın ve repoya koymayın. Anahtar değişirse tüm cihazların yeniden abone olması gerekir.
"""
import base64

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import ec
from django.core.management.base import BaseCommand


def b64(veri):
    return base64.urlsafe_b64encode(veri).rstrip(b'=').decode()


class Command(BaseCommand):
    help = 'Web Push (VAPID) anahtar çifti üretir: SA_VAPID_ACIK ve SA_VAPID_GIZLI.'

    def handle(self, *args, **options):
        anahtar = ec.generate_private_key(ec.SECP256R1())
        acik = anahtar.public_key().public_bytes(
            serialization.Encoding.X962, serialization.PublicFormat.UncompressedPoint,
        )
        self.stdout.write(f'SA_VAPID_ACIK={b64(acik)}')
        self.stdout.write(f'SA_VAPID_GIZLI={b64(anahtar.private_numbers().private_value.to_bytes(32, "big"))}')
