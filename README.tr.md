<div align="center">

<img src="docs/img/logo.svg" alt="Sahne Arkası logosu" width="88">

# SAHNE ARKASI

**Bağımsız tiyatro toplulukları ve üniversite kulüpleri için prova & prodüksiyon yönetim uygulaması.**
Provaları planlayın, kimin geleceğini öğrenin, sürümlü senaryoyu paylaşın, repliklerinizi çalışın, teknik ekibi organize edin — hepsi tek sahnede.

[![CI](https://github.com/oefeali/sahne-arkasi/actions/workflows/ci.yml/badge.svg)](https://github.com/oefeali/sahne-arkasi/actions/workflows/ci.yml)
[![Lisans: MIT](https://img.shields.io/badge/lisans-MIT-c9a24b.svg)](LICENSE)
![Python](https://img.shields.io/badge/python-3.12%2B-3776ab.svg)
![Django](https://img.shields.io/badge/django-5.2%20LTS-0c4b33.svg)

🇬🇧 [English README](README.md)

### 🎭 [**Canlı demo → sahne-arkasi.onrender.com**](https://sahne-arkasi.onrender.com)

**“Ziyaretçi olarak gez”** düğmesine basın — kayıt yok, parola yok, salt okunur.
📱 **Android uygulaması:** mağaza gerekmeden kurulan imzalı bir `.apk` — derleme ve kurulum: [android/README.md](android/README.md).

📱 **Uygulama olarak kurun:** Android / bilgisayarda Chrome veya Edge — sayfanın altındaki *“Uygulamayı yükle”* (ya da tarayıcı menüsü →
*Uygulamayı yükle*); iPhone — Safari'de *Paylaş → Ana Ekrana Ekle*.
<sub>Ücretsiz barındırma: bir süre kullanılmayınca ilk açılış sunucu uyandığı için yaklaşık bir dakika sürebilir; demo verisi her
açılışta yeniden kurulur (orada açılan hesaplar sunucu yeniden başlayınca silinir).
Adresi telefonda elle mi yazıyorsunuz? Noktasız `i` kullanın: `sahne-arkasi` (`sahne-arkası` değil) — yanlış adres, yalnızca “Not Found” yazan bir sayfa açar.</sub>

<img src="docs/img/02-panel-yonetmen.png" alt="Yönetmen paneli" width="860">

</div>

---

## Çözdüğü problem

Amatör tiyatro toplulukları WhatsApp, Drive ve Excel arasında dolaşır: prova saatleri sohbette kaybolur, kimin
geleceği belli olmaz, senaryonun üç farklı sürümü dolaşır, ses–kostüm ekibinin işlerini takip edeceği bir yer yoktur.
Slack, Trello, Notion gibi genel araçlar *tiyatro dilini* konuşmaz.

**Sahne Arkası**, bir topluluğu yönetmenin düşündüğü gibi modeller: **kadro**, **provalar**, **değişen bir senaryo**,
**karakterler** ve **teknik ekip**.

## Özellikler

| | |
|---|---|
| 🏛️ **Çok topluluklu yapı** | Her topluluk kendi verisiyle yalıtılmış bir kiracıdır. Aynı kişi bir toplulukta yönetmen, diğerinde oyuncu olabilir; roller (yönetmen / oyuncu / teknik ekip) **topluluk bazlıdır**. Üyeler davet koduyla katılır. |
| 📅 **Prova takvimi + yoklama** | Tarih, saat *aralığı*, mekân ve kadro. Oyuncular *katılıyorum / belki / katılamıyorum* der (nottan da bırakabilir); yönetmen canlı özet görür. **Çakışma denetimi** (aynı mekân veya aynı oyuncular) ve seriler için **haftalık tekrar**. **Sahne bazlı çağrı:** "1. Perde — 2. Sahne"yi seçin, o sahnede konuşan karakterlerin oyuncuları işaretlensin (oyuncusu atanmamış karakterler adıyla gösterilir); sahne provayla birlikte kaydedilir, oyuncular neye hazırlanacağını bilir. Aylık takvim ve mobilde ajanda görünümü. |
| 📜 **Sürümlü senaryo** | Metin **ve dosya** her kayıtta sürüme alınır. İki sürümü hızlı, **kelime düzeyinde diff** ile karşılaştırın (değişmeyen bölümler katlanır), eski dosyaları indirin, eski bir sürüme **geri dönün** (yeni sürüm olarak kaydedilir — geçmiş asla kaybolmaz). |
| 🎭 **Repliklerim** | Senaryo metni konuşmalara ayrıştırılır. Oyuncu yalnızca **kendi repliklerini**, her birinin **tetikleyen önceki replikiyle** görür; yerleşik bir ezber modu. |
| 🌳 **Karakter ağacı** | Oyun → küme → karakter hiyerarşisi; oyuncu ataması, paylaşımlı veya **özel** notlar. Canlı arama, "yalnızca benimkiler" filtresi, daraltılabilir dallar. |
| 🛠️ **Teknik ekip panosu** | Kanban tarzı görev panosu (kostüm, dekor, ışık, ses, aksesuar…); sorumlu, son tarih ve gecikme vurgusu. |
| 🔔 **Hatırlatmalar** | Uygulama içi uyarılar, tarayıcı bildirimleri, **kişi başına ayrı ve asla tekrarlanmayan e-posta hatırlatmaları** ve Google/Apple/Outlook takvimine abone olunabilen gizli **iCal** adresi. |
| 💬 **Topluluk sohbeti** | Her topluluğa bir sohbet odası: yeni mesajlar sayfa yenilenmeden birkaç saniyede gelir, menüde (ve kurulu uygulamanın simgesinde) **okunmamış rozeti**, mesajı yazan ya da yönetmen silebilir, gönderim hız sınırlıdır, ziyaretçi okur ama yazamaz. Bildirimleri açan üyeye yeni mesaj, uygulama kapalıyken de telefonuna **bildirim** olarak gelir. |
| 📱 **Kurulabilir uygulama** | **PWA**: telefonun ana ekranına kurulur, kendi simgesiyle tam ekran açılır, statik dosyaları hız için saklar ve bağlantı yokken çevrimdışı sayfası gösterir — mağaza gerekmez. Telefonda **alt sekme çubuğu** (Panel, Takvim, Provalar, Sohbet, Daha fazla) ana bölümlere tek dokunuşla götürür; simgeye basılı tutunca kısayollar çıkar, kurulum penceresinde telefon ve geniş ekran görüntüleri yer alır. Kişisel sayfalar cihazda asla saklanmaz. |
| 👀 **Ziyaretçi modu** | Herkese açık demo sitelerinde tek tıkla, parola paylaşmadan **salt okunur ziyaretçi girişi**. Ziyaretçi tüm ekranları gezebilir; yazma işlemleri, hesap sayfaları ve davet kodu **sunucu tarafında** engellenir. |
| 🔐 **Hesap** | Kayıt, **kaba kuvvet kilidiyle** giriş, e-postayla parola sıfırlama, profil ve kendi kendine **hesap silme** (KVKK). |

## Ekran görüntüleri

| | | |
|---|---|---|
| ![Prova yoklaması](docs/img/04-prova-yoklama.png) | ![Sürüm karşılaştırma](docs/img/05-senaryo-diff.png) | ![Repliklerim](docs/img/06-repliklerim.png) |
| **Yoklama ve kadro** | **Kelime düzeyinde sürüm diff'i** | **Tetik replikli "Repliklerim"** |
| ![Takvim](docs/img/03-takvim.png) | ![Görev panosu](docs/img/07-gorev-panosu.png) | ![Üyeler](docs/img/08-topluluk-uyeler.png) |
| **Aylık takvim** | **Teknik ekip panosu** | **Üyeler, roller ve davet kodu** |
| ![Ana sayfa](docs/img/01-ana-sayfa.png) | ![Karakter ağacı](docs/img/11-karakter-agaci.png) | <img src="docs/img/12-mobil-panel.png" width="200" alt="Mobil panel"> |
| **Karşılama sayfası** | **Karakter ağacı** | **Mobil** |

## Teknoloji

- **Arka uç:** Python 3.12+, Django 5.2 LTS, sunucu taraflı şablonlar (SPA yok, derleme adımı yok)
- **Veritabanı:** Yerelde SQLite, üretimde `DATABASE_URL` ile PostgreSQL
- **Ön yüz:** Bootstrap 5 + özel "tiyatro afişi" tasarım sistemi, saf JavaScript — tüm varlıklar **kendi sunucumuzdan** (CDN çağrısı yok)
- **Operasyon:** Gunicorn, WhiteNoise, Docker + Compose, Render blueprint, GitHub Actions CI
- **Kalite:** pytest (377 test, ~%98 kapsama), ruff; CI'da migrasyon tutarlılığı ve `check --deploy` kapıları

## Hızlı başlangıç

**Windows** — `baslat.bat` dosyasına çift tıklayın. Sanal ortamı kurar, bağımlılıkları yükler, veritabanını
hazırlar, ilk çalıştırmada demo verisini yükler ve tarayıcıyı açar.

**macOS / Linux**

```bash
sh baslat.sh
```

**Elle kurulum**

```bash
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
python manage.py migrate
python manage.py demo_veri --parola sahne-demo-2026 --yonetici   # isteğe bağlı demo verisi (yalnızca geliştirme)
python manage.py runserver
```

**Docker (PostgreSQL, üretime yakın)**

```bash
docker compose up --build        # http://localhost:8000
```

> **Sorun giderme:** `no such column: …` veya `no such table: …` hatası, veritabanı şemasının koddan geride olduğunu gösterir
> (ör. yeni değişiklikler çekildikten sonra ya da sunucu `baslat.bat` olmadan başlatıldığında). `python manage.py migrate` çalıştırın.
> İlk (tek topluluklu) sürümün verileri otomatik olarak tek bir topluluğa taşınır; önemliyse önce `db.sqlite3` dosyasını yedekleyin.

### Demo hesapları (yalnızca yerel geliştirme)

`demo_veri` sonrasında tüm hesapların parolası komutta verdiğiniz parolaydır (yukarıda `sahne-demo-2026`).

| Rol | Kullanıcı adı |
|-----|---------------|
| Yönetmen (`--yonetici` ile Django süper yöneticisi de) | `deniz` |
| Yönetmen | `selim` |
| Teknik ekip | `tuna`, `ilayda` |
| Oyuncu | `aylin`, `bora`, `cansu`, `doruk`, `ece`, `firat`, `gamze`, `hakan`, `isil`, `kerem` |

> `demo_veri`, `DEBUG` kapalıyken `--zorla` verilmedikçe **çalışmayı reddeder**; böylece herkese açık bir yayına
> yanlışlıkla varsayılan parolalı süper yönetici girmez. Örnek oyunlar bu proje için yazılmış özgün, kurgusal metinlerdir.

## Yapılandırma

Her şey ortam değişkenleriyle ayarlanır (yerelde `.env` dosyası okunur). Ayrıntı: [`.env.example`](.env.example).

| Değişken | Amaç |
|----------|------|
| `DJANGO_SETTINGS_MODULE` | `sahne_arkasi.settings.dev` (`manage.py` varsayılanı) · `.prod` (WSGI/ASGI varsayılanı) · `.test` |
| `DJANGO_SECRET_KEY` | **Üretimde zorunlu** — olmadan uygulama açılmaz |
| `DJANGO_ALLOWED_HOSTS`, `DJANGO_CSRF_TRUSTED_ORIGINS` | İzinli adresler (`RENDER_EXTERNAL_HOSTNAME` otomatik alınır) |
| `DATABASE_URL` | PostgreSQL vb.; yoksa yerel SQLite |
| `SA_MEDIA_YOLU`, `SA_MAKS_DOSYA_MB` | Yüklenen senaryo dosyalarının yeri; azami boyut |
| `EMAIL_*`, `DEFAULT_FROM_EMAIL` | Parola sıfırlama ve hatırlatmalar için SMTP (varsayılan: konsol) |
| `SA_ZIYARETCI_MODU` | Parolasız, salt okunur ziyaretçi girişini açar (`SA_DEMO_YUKLE=1` ise varsayılan açık) |
| `SA_ZAMANLAYICI_ANAHTARI` | Saatlik GitHub Actions işinin prova hatırlatmalarını göndermek için çağırdığı `POST /zamanlayici/hatirlat/` ucunun gizli anahtarı; boşsa uç kapalıdır (404). Aynı değer GitHub gizli değeri `SA_ZAMANLAYICI_ANAHTARI` olarak da girilir |
| `SA_ANDROID_PAKET`, `SA_ANDROID_SHA256` | Android uygulamasının (TWA) paket adı ve imza sertifikası parmak izleri; `/.well-known/assetlinks.json` adresinde sunulur (ayarlanmazsa boş liste) |
| `SITE_*` | Site adı/URL'si ve gizlilik (KVKK) sayfasında görünen veri sorumlusu bilgileri |

## Mimari özeti

Her istek, **etkin topluluğu ve kullanıcının o topluluktaki rolünü** belirleyen `AktifToplulukMiddleware`'den geçer.
Tüm görünümler sorgularını bu topluluktan türetir; yani topluluklar arası erişim (IDOR) tasarım gereği imkânsızdır ve
parametrik testlerle güvence altındadır. Ayrıntılar, kararlar ve terim sözlüğü: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

Veri modeli için İngilizce README'deki ER diyagramına bakın.

## Güvenlik özeti

- Roller kayıtta **seçilmez**; yönetmen topluluk içinde atar.
- Her nesnede, yüklemede, indirmede, iCal akışında ve form seçeneğinde kiracı yalıtımı; regresyon testleriyle korunur.
- Yüklemeler doğrulanır (uzantı, boyut, **dosya imzası**), tahmin edilemez adlarla saklanır ve yalnızca
  **yetkili görünümlerden indirme olarak** sunulur; herkese açık `/media/` yolu yoktur.
- Sahte `X-Forwarded-For` ile **aşılamayan** giriş kilidi (ek olarak hesap başına üst sınır), yönetim paneli girişinde de aynı kilit, işçi
  süreçler arasında paylaşılan sayaçlar, kayıt ve ziyaretçi girişi hız sınırları; yalnızca POST ile çıkış; her yerde CSRF; güvenli `next` yönlendirmeleri.
- Katı **İçerik Güvenliği Politikası** (satır içi betik yok), oturumlu sayfalarda `no-store`, girdi uzunluk sınırları ve **maliyeti sınırlı senaryo karşılaştırması**.
- Saldırgan gözüyle yazılmış testlerle denetlendi (her girdide XSS taraması, CSRF taraması, yükleme saldırıları, açık yönlendirme, DoS) —
  bkz. [docs/SECURITY_AUDIT.md](docs/SECURITY_AUDIT.md).
- Üretim ayarları güvenli başarısız olur (`SECRET_KEY` yoksa açılmaz), HTTPS/HSTS/güvenli çerezler açık, `check --deploy` CI kapısıdır.
- Hatırlatma e-postaları **tek tek** gönderilir (adresler birbirine görünmez) ve tekrarı önlemek için kaydedilir.

Güvenlik açıklarını lütfen özel olarak bildirin: [SECURITY.md](SECURITY.md).

## Geliştirme

```bash
make setup     # sanal ortam + geliştirme bağımlılıkları   (Windows: pip install -r requirements-dev.txt)
make test      # kapsama raporlu pytest
make lint      # ruff
make check     # django check + migrasyon tutarlılığı
```

README ekran görüntülerini yeniden üretmek için (kurulu Edge/Chrome'u kullanır, tarayıcı indirmez):

```bash
pip install -r requirements-docs.txt && python scripts/ekran_goruntuleri.py
```

Prova hatırlatmaları saatte bir çalışır. Render'ın ücretsiz planında cron olmadığı için canlı sitede
[`hatirlat.yml`](.github/workflows/hatirlat.yml) iş akışı siteyi çağırır; aynı rastgele değeri Render ortam değişkeni ve GitHub Actions
gizli değeri `SA_ZAMANLAYICI_ANAHTARI` olarak girin (adımlar: [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md#scheduled-reminders)). Başka
ortamlarda komutu cron / Windows Görev Zamanlayıcı ile çalıştırın:

```bash
python manage.py prova_hatirlat --saat 24        # önizleme için --dry-run
```

## Belgeler

[Mimari](docs/ARCHITECTURE.md) · [Yayına alma](docs/DEPLOYMENT.md) · [Güvenlik denetimi](docs/SECURITY_AUDIT.md) · [Gereksinimler](docs/REQUIREMENTS.md) · [Yol haritası](docs/ROADMAP.md) ·
[Katkı](CONTRIBUTING.md) · [Değişiklik günlüğü](CHANGELOG.md) · [Üçüncü taraf bildirimleri](THIRD_PARTY_NOTICES.md)

## Lisans

[MIT](LICENSE) © 2026 Efe Ali Ocaklı
