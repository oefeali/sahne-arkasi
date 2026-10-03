"""
Senaryo sürümleri için satır tabanlı diff.

`difflib.SequenceMatcher` kullanır (uzun metinlerde `ndiff`'ten çok daha hızlı),
değişmeyen uzun bölümleri katlar ve değişen satır çiftlerinde kelime düzeyinde
vurgu üretir.
"""
import difflib
import re
from collections import Counter
from dataclasses import dataclass, field

from django.utils.html import conditional_escape, format_html
from django.utils.safestring import mark_safe

BAGLAM_SATIRI = 2  # Değişikliğin çevresinde gösterilecek aynı satır sayısı
_KELIME = re.compile(r'\s+|\w+|[^\w\s]', re.UNICODE)

# --- Hizmet reddi (DoS) sınırları -------------------------------------------------------
# SequenceMatcher en kötü durumda karesel çalışır; kötü niyetli ya da çok büyük bir metin
# (ör. tek satırda 80 KB) sunucu işçisini dakikalarca kilitleyebilir. Bu yüzden:
MAKS_SATIR = 20_000                   # bundan uzun metinlerde fark hesaplanmaz
TAM_ESLESME_MALIYET_SINIRI = 4_000_000  # bunun altında satır eşleme tam doğrulukla (~0,35 sn en kötü)
KELIME_CIFT_SINIRI = 2_000_000        # tek satır çifti için: belirteç sayıları çarpımı
KELIME_TOPLAM_BUTCE = 8_000_000       # tüm fark için toplam kelime düzeyi iş bütçesi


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


def _kelime_vurgusu(eski, yeni, butce):
    """
    İki satır arasındaki kelime farklarını <mark> ile işaretler.

    Satırlar çok uzunsa ya da toplam bütçe bittiyse ``None`` döner (çağıran satırı bütün
    olarak değişmiş gösterir). ``butce`` tek elemanlı, değiştirilebilir bir listedir.
    """
    a, b = _KELIME.findall(eski), _KELIME.findall(yeni)
    maliyet = len(a) * len(b)
    if maliyet > KELIME_CIFT_SINIRI or maliyet > butce[0]:
        return None
    butce[0] -= maliyet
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


def _satir_esleyici(eski, yeni):
    """
    Satır eşleyicisi. En kötü durum maliyeti (aynı satırların çiftleri) küçükse tam doğruluk
    için `autojunk` kapalı çalışır; büyükse sık geçen satırlar (boş satır, tekrar eden replik
    adı) eşleşme çapası sayılmaz (`autojunk`): karesel süre önlenir, özgün satırlar yine
    doğru eşleşir (bitişik tekrar eden satırlar eşleşmeye yine dahil edilir).
    """
    sayim_eski, sayim_yeni = Counter(eski), Counter(yeni)
    maliyet = sum(n * sayim_yeni[satir] for satir, n in sayim_eski.items() if satir in sayim_yeni)
    return difflib.SequenceMatcher(None, eski, yeni, autojunk=maliyet > TAM_ESLESME_MALIYET_SINIRI)


def satir_farki(eski_metin, yeni_metin, baglam=BAGLAM_SATIRI):
    eski = (eski_metin or '').splitlines()
    yeni = (yeni_metin or '').splitlines()
    sonuc = FarkSonucu()

    if len(eski) > MAKS_SATIR or len(yeni) > MAKS_SATIR:
        if eski == yeni:
            sonuc.satirlar.append(FarkSatiri('gap', '…', 'Metinler aynı.'))
            return sonuc
        sonuc.eklenen, sonuc.silinen = len(yeni), len(eski)
        sonuc.satirlar.append(FarkSatiri(
            'gap', '…',
            f'Metin satır satır karşılaştırılamayacak kadar uzun (en fazla {MAKS_SATIR} satır). '
            'Sürüm dosyalarını indirerek karşılaştırabilirsiniz.',
        ))
        return sonuc

    esleyici = _satir_esleyici(eski, yeni)
    butce = [KELIME_TOPLAM_BUTCE]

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
            vurgulu = _kelime_vurgusu(eski_blok[k], yeni_blok[k], butce)
            if vurgulu is not None:
                eski_gosterim[k], yeni_gosterim[k] = vurgulu

        for k, metin in enumerate(eski_gosterim):
            sonuc.satirlar.append(FarkSatiri('del', '−', metin, i1 + k + 1, None))
        for k, metin in enumerate(yeni_gosterim):
            sonuc.satirlar.append(FarkSatiri('add', '+', metin, None, j1 + k + 1))

    return sonuc
