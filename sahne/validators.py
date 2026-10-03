"""Yüklenen dosyalar için doğrulayıcılar."""
import os

from django.conf import settings
from django.core.exceptions import ValidationError

# uzantı -> izin verilen dosya imzaları (magic bytes); None = imza denetimi yok
IZINLI_UZANTILAR = {
    '.pdf': (b'%PDF-',),
    '.docx': (b'PK\x03\x04',),
    '.odt': (b'PK\x03\x04',),
    '.doc': (b'\xd0\xcf\x11\xe0',),
    '.rtf': (b'{\\rtf',),
    '.txt': None,
}


def izinli_uzantilar_metni():
    return ', '.join(sorted(uzanti.lstrip('.') for uzanti in IZINLI_UZANTILAR))


def senaryo_dosyasi_dogrula(dosya):
    """Uzantı, boyut ve içerik imzasını denetler (yalnızca yeni yüklemeler için)."""
    # Depolamada zaten kayıtlı bir dosya yeniden doğrulanmaz
    if getattr(dosya, '_committed', False):
        return

    uzanti = os.path.splitext(dosya.name or '')[1].lower()
    if uzanti not in IZINLI_UZANTILAR:
        raise ValidationError(
            'Bu dosya türü desteklenmiyor. İzin verilenler: %(izinli)s.',
            code='uzanti',
            params={'izinli': izinli_uzantilar_metni()},
        )

    maks_mb = settings.SA_MAKS_DOSYA_MB
    if dosya.size > maks_mb * 1024 * 1024:
        raise ValidationError(
            'Dosya en fazla %(mb)s MB olabilir.', code='boyut', params={'mb': maks_mb}
        )

    imzalar = IZINLI_UZANTILAR[uzanti]
    bas = dosya.read(8)
    dosya.seek(0)
    if imzalar is not None and not any(bas.startswith(imza) for imza in imzalar):
        raise ValidationError(
            'Dosya içeriği uzantısıyla uyuşmuyor; bozuk veya sahte olabilir.',
            code='imza',
        )
    if uzanti == '.txt':
        ornek = dosya.read(4096)
        dosya.seek(0)
        if b'\x00' in ornek:
            raise ValidationError('Bu dosya düz metin değil.', code='imza')
