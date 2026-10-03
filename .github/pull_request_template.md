## What & why / Ne ve neden

<!-- Kısaca değişikliği ve gerekçesini açıklayın. -->

## Checklist / Kontrol listesi

- [ ] `pytest` geçiyor (`make test`) ve yeni davranış için test eklendi
- [ ] `ruff check .` temiz (`make lint`)
- [ ] Model değişikliği varsa migrasyon eklendi (`python manage.py makemigrations --check`)
- [ ] Yetki kontrolü gereken görünümler `request.topluluk` ile kapsamlandı (topluluklar arası veri sızıntısı yok)
- [ ] Arayüz değişikliği varsa mobil ve klavye erişimi denendi
- [ ] Gerekiyorsa `README`/`docs`/`CHANGELOG` güncellendi
