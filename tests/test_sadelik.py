"""GR-05: daha sakin arayüz — her bilgi bir kez, görünüm başına tek pirinç düğme, Cinzel yalnızca hiyerarşide."""
from pathlib import Path

from django.conf import settings
from django.urls import reverse

SABLONLAR = Path(settings.BASE_DIR) / 'sahne' / 'templates'


class TestSablonYorumu:
    def test_prova_formu_yorumu_metin_olarak_basmaz(self, yonetmen_c, senaryo):
        # Django'nun {# #} yorumu tek satırlıktır; satıra bölünürse sayfada düz metin olarak görünür
        html = yonetmen_c.get(reverse('sahne:prova_olustur')).content.decode()
        assert '{#' not in html and '#}' not in html

    def test_hicbir_sablonda_bolunmus_yorum_yok(self):
        bolunmus = [
            f'{yol.relative_to(SABLONLAR)}:{no}'
            for yol in SABLONLAR.rglob('*.html')
            for no, satir in enumerate(yol.read_text(encoding='utf-8').splitlines(), 1)
            if '{#' in satir and '#}' not in satir.split('{#', 1)[1]
        ]
        assert bolunmus == []
