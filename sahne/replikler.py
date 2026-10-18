"""
Senaryo metninden konuşmaları ayrıştırır ve bir oyuncunun repliklerini bulur.

Desteklenen biçim (Türkçe tiyatro metinlerinde yaygın):

    THESEUS
    Güzel Hippolyta, düğün saatimiz yaklaşıyor;
    Mutlu dört gün yeni bir ayı getirecek.

    HIPPOLYTA (yavaşça)
    Dört gün çabucak gecelere gömülecek.

Konuşmacı adı, tek başına ve BÜYÜK HARFLE yazılmış bir satırdır (isteğe bağlı
parantezli yönerge ya da iki nokta üst üste ile). Boş satırla ayrılan diğer
bloklar (perde başlıkları, sahne yönergeleri) "anlatım" sayılır.
"""
import re
from dataclasses import dataclass, field

_KONUSMACI = re.compile(
    r"^\s*(?P<ad>[A-ZÇĞİÖŞÜÂÊÎÔÛ][A-ZÇĞİÖŞÜÂÊÎÔÛ'.\- ]{0,38}?)"
    r"\s*(?:\((?P<yonerge>[^)]*)\))?\s*:?\s*$"
)
_PARANTEZ = re.compile(r'\([^)]*\)')
_BASLIK = re.compile(
    r'^\s*(?:\d+\s*\.\s*)?(?:PERDE|SAHNE|TABLO|BÖLÜM|BİRİNCİ|İKİNCİ|ÜÇÜNCÜ|DÖRDÜNCÜ)\b', re.IGNORECASE
)
_PERDE = re.compile(r'\bPERDE\b', re.IGNORECASE)


def tr_buyuk(metin):
    """Türkçe'ye uygun büyük harfe çevirme (i → İ, ı → I)."""
    return metin.replace('i', 'İ').replace('ı', 'I').upper()


def ad_normallestir(ad):
    ad = _PARANTEZ.sub(' ', ad)
    ad = re.sub(r"[^\wÇĞİÖŞÜÂÊÎÔÛçğıöşüâêîôû' -]", ' ', ad)
    return ' '.join(tr_buyuk(ad).split())


@dataclass
class Blok:
    tur: str                       # 'konusma' | 'anlatim'
    konusmaci: str = ''            # normalleştirilmiş büyük harf ad
    yonerge: str = ''
    satirlar: list[str] = field(default_factory=list)
    benim: bool = False
    tetik: str = ''                # önceki konuşmanın son satırı (replik sırası)


def bloklara_ayir(icerik):
    """Metni konuşma/anlatım bloklarına böler."""
    bloklar = []
    for parca in re.split(r'\n\s*\n', (icerik or '').strip()):
        satirlar = [s.rstrip() for s in parca.splitlines() if s.strip()]
        if not satirlar:
            continue
        eslesme = _KONUSMACI.match(satirlar[0]) if len(satirlar) > 1 else None
        # Tek satırlık bloklar (başlıklar) konuşmacı sayılmaz
        if eslesme and any(h.isalpha() for h in eslesme.group('ad')):
            bloklar.append(Blok(
                tur='konusma',
                konusmaci=ad_normallestir(eslesme.group('ad')),
                yonerge=(eslesme.group('yonerge') or '').strip(),
                satirlar=satirlar[1:],
            ))
        else:
            bloklar.append(Blok(tur='anlatim', satirlar=satirlar))

    # Kapak sayfası: büyük harfli oyun adı konuşmacı sanılmasın. Sonrasında bir
    # perde/sahne başlığı geliyorsa ilk blok başlık sayfasıdır.
    if (
        bloklar and bloklar[0].tur == 'konusma'
        and any(b.tur == 'anlatim' and _BASLIK.match(b.satirlar[0]) for b in bloklar[1:])
    ):
        ilk = bloklar[0]
        bloklar[0] = Blok(tur='anlatim', satirlar=[ilk.konusmaci.title(), *ilk.satirlar])
    return bloklar


def konusmaci_eslesiyor_mu(konusmaci, karakter_adi):
    """
    'LYUBOV' ↔ 'Lyubov Ranevskaya', 'BOTTOM' ↔ 'Bottom (Dokumacı)' gibi
    eşleşmeleri yakalar.
    """
    karakter = ad_normallestir(karakter_adi)
    if not konusmaci or not karakter:
        return False
    if konusmaci == karakter:
        return True
    konusmaci_kelimeleri = set(konusmaci.split())
    karakter_kelimeleri = set(karakter.split())
    return (
        konusmaci_kelimeleri <= karakter_kelimeleri
        or karakter_kelimeleri <= konusmaci_kelimeleri
    )


def sahnelere_ayir(icerik):
    """
    Metni perde/sahne başlıklarına böler: [(başlık, [konuşmacılar]), ...].

    "2. SAHNE" gibi perdesiz başlıklar son perdenin adıyla birleştirilir; ilk
    başlıktan önceki konuşmalar ve konuşmasız bölümler (ör. perde başlığının
    hemen ardından gelen sahne başlığı) atlanır. Başlıksız metin → [].
    """
    sahneler, perde = [], ''
    for blok in bloklara_ayir(icerik):
        if blok.tur == 'anlatim' and _BASLIK.match(blok.satirlar[0]):
            baslik = ' '.join(blok.satirlar[0].split())
            if _PERDE.search(baslik):
                perde = re.split(r'\s+[—–-]\s+', baslik)[0]   # "1. PERDE — 1. SAHNE" → "1. PERDE"
            elif perde:
                baslik = f'{perde} — {baslik}'
            sahneler.append((baslik, []))
        elif blok.tur == 'konusma' and sahneler and blok.konusmaci not in sahneler[-1][1]:
            sahneler[-1][1].append(blok.konusmaci)
    return [s for s in sahneler if s[1]]


def replikleri_isaretle(icerik, karakter_adlari):
    """Bloklarda `benim` ve `tetik` alanlarını doldurup listeyi döndürür."""
    bloklar = bloklara_ayir(icerik)
    onceki_konusma = None
    for blok in bloklar:
        if blok.tur != 'konusma':
            continue
        blok.benim = any(
            konusmaci_eslesiyor_mu(blok.konusmaci, ad) for ad in karakter_adlari
        )
        if blok.benim and onceki_konusma is not None:
            blok.tetik = onceki_konusma.satirlar[-1] if onceki_konusma.satirlar else ''
        onceki_konusma = blok
    return bloklar
