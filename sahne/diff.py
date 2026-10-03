"""
Senaryo sürümleri için satır tabanlı diff.

`difflib.SequenceMatcher` kullanır (uzun metinlerde `ndiff`'ten çok daha hızlı),
değişmeyen uzun bölümleri katlar ve değişen satır çiftlerinde kelime düzeyinde
vurgu üretir.
"""
import difflib
import re
from dataclasses import dataclass, field

from django.utils.html import conditional_escape, format_html
from django.utils.safestring import mark_safe

BAGLAM_SATIRI = 2  # Değişikliğin çevresinde gösterilecek aynı satır sayısı
_KELIME = re.compile(r'\s+|\w+|[^\w\s]', re.UNICODE)


@dataclass
class FarkSatiri:
    tur: str            # 'add' | 'del' | 'eq' | 'gap'
    isaret: str         # '+', '-', ' ' ya da '…'
    html: str           # kaçışlı (güvenli) HTML
    eski_no: int | None = None
    yeni_no: int | None = None


@dataclass
class FarkSonucu:
    satirlar: list[FarkSatiri] = field(default_factory=list)
    eklenen: int = 0
    silinen: int = 0

    @property
    def degisti_mi(self):
        return bool(self.eklenen or self.silinen)


def _kelime_vurgusu(eski, yeni):
    """İki satır arasındaki kelime farklarını <mark> ile işaretler."""
    a, b = _KELIME.findall(eski), _KELIME.findall(yeni)
    esleyici = difflib.SequenceMatcher(None, a, b, autojunk=False)
    eski_html, yeni_html = [], []
    for islem, i1, i2, j1, j2 in esleyici.get_opcodes():
        eski_parca = ''.join(a[i1:i2])
        yeni_parca = ''.join(b[j1:j2])
        if islem == 'equal':
            eski_html.append(conditional_escape(eski_parca))
            yeni_html.append(conditional_escape(yeni_parca))
        else:
            if eski_parca:
                eski_html.append(format_html('<mark>{}</mark>', eski_parca))
            if yeni_parca:
                yeni_html.append(format_html('<mark>{}</mark>', yeni_parca))
    return mark_safe(''.join(eski_html)), mark_safe(''.join(yeni_html))


def satir_farki(eski_metin, yeni_metin, baglam=BAGLAM_SATIRI):
    eski = (eski_metin or '').splitlines()
    yeni = (yeni_metin or '').splitlines()
    esleyici = difflib.SequenceMatcher(None, eski, yeni, autojunk=False)
    sonuc = FarkSonucu()

    for islem, i1, i2, j1, j2 in esleyici.get_opcodes():
        if islem == 'equal':
            blok = list(range(i2 - i1))
            if len(blok) > 2 * baglam + 1:
                # Başta/sonda yalnızca bir yanında değişiklik olan uçlar kısalır
                bas = baglam if sonuc.satirlar else 0
                son = baglam if (i2 < len(eski) or j2 < len(yeni)) else 0
                gizlenen = len(blok) - bas - son
                for k in blok[:bas]:
                    sonuc.satirlar.append(FarkSatiri(
                        'eq', ' ', conditional_escape(eski[i1 + k]), i1 + k + 1, j1 + k + 1))
                if gizlenen > 0:
                    sonuc.satirlar.append(FarkSatiri(
                        'gap', '…', f'{gizlenen} değişmeyen satır'))
                for k in blok[len(blok) - son:]:
                    sonuc.satirlar.append(FarkSatiri(
                        'eq', ' ', conditional_escape(eski[i1 + k]), i1 + k + 1, j1 + k + 1))
            else:
                for k in blok:
                    sonuc.satirlar.append(FarkSatiri(
                        'eq', ' ', conditional_escape(eski[i1 + k]), i1 + k + 1, j1 + k + 1))
            continue

        eski_blok, yeni_blok = eski[i1:i2], yeni[j1:j2]
        sonuc.silinen += len(eski_blok)
        sonuc.eklenen += len(yeni_blok)
        ortak = min(len(eski_blok), len(yeni_blok)) if islem == 'replace' else 0

        # Değiştirilen satır çiftleri: kelime düzeyinde vurgula
        eski_gosterim = [conditional_escape(s) for s in eski_blok]
        yeni_gosterim = [conditional_escape(s) for s in yeni_blok]
        for k in range(ortak):
            eski_gosterim[k], yeni_gosterim[k] = _kelime_vurgusu(eski_blok[k], yeni_blok[k])

        for k, metin in enumerate(eski_gosterim):
            sonuc.satirlar.append(FarkSatiri('del', '−', metin, i1 + k + 1, None))
        for k, metin in enumerate(yeni_gosterim):
            sonuc.satirlar.append(FarkSatiri('add', '+', metin, None, j1 + k + 1))

    return sonuc
