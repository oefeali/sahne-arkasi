# Oracle Cloud'a taşıma (Always Free)

Neden: Render'ın ücretsiz planı 15 dakika boşta kalınca uyuyor (ilk açılış 30–120 sn) ve sunucu ABD'de, veritabanı (Neon)
Frankfurt'ta olduğu için her sayfa 1,5–3 sn sürüyordu. Oracle'ın Frankfurt bölgesindeki ücretsiz sunucusu hiç uyumaz ve
veritabanıyla aynı şehirdedir.

Kurulan: sunucuda Docker ile **uygulama + Caddy** (Let's Encrypt HTTPS'i kendisi alır ve yeniler). Veritabanı Neon'da kalır →
veri taşıma yok. Yüklenen senaryolar artık kalıcı bir Docker diskinde (Render'da kalıcı değildi). `main`'e her birleştirmede,
CI geçince GitHub Actions sunucuyu SSH ile günceller.

Hesap açmak, kart bilgisi ve Oracle/GitHub panellerindeki işlemler **senin** yapacağın adımlardır; gerisi bu klasördeki betiklerde.

## 1. Oracle hesabı
1. https://www.oracle.com/cloud/free/ → hesap aç. **Home region: Germany Central (Frankfurt)** seç — sonradan değişmez.
   Kimlik doğrulama için kart istenebilir; Always Free kaynakları ücretlendirilmez.
2. Önerilen: hesabı **Pay As You Go**'ya yükselt ve *Billing → Budgets* altında 1 $'lık bütçe uyarısı kur. Always Free
   kaynakları yine ücretsizdir, ama Oracle boşta duran (7 günde işlemci kullanımı %20'nin altında) ücretsiz sunucuları geri
   alabiliyor; bu kural yükseltilmiş hesaplarda uygulanmıyor. Bu site çoğu zaman boşta olacağı için önemli.

## 2. Sunucu
1. *Compute → Instances → Create instance*
   - Image: **Canonical Ubuntu 24.04**
   - Shape: **VM.Standard.A1.Flex** (Ampere), 2 OCPU / 12 GB yeter. "Out of capacity" derse başka bir *availability domain*
     dene ya da sonra tekrar dene; olmazsa **VM.Standard.E2.1.Micro** (betik 2 GB takas alanı ekler).
   - SSH: "Generate a key pair" → özel anahtarı indir (ör. `C:\Users\manis\.ssh\oracle.key`).
2. *Networking → IP Management → Reserved public IPs*: sunucunun genel IP'sini **rezerve et** (yeniden başlatınca değişmesin).
3. Sunucunun VCN'i → *Security Lists → Default* → **Ingress rules** ekle (Source `0.0.0.0/0`): TCP **80**, TCP **443**, UDP **443**.

## 3. Alan adı
Caddy'nin sertifika alabilmesi için IP'ye yönlenen bir ad gerekir:
- **Önerilen — DuckDNS (ücretsiz):** https://www.duckdns.org → GitHub ile giriş → `sahne-arkasi` alt alanı → IP'yi yaz.
  Adres: `sahne-arkasi.duckdns.org`. IP değişse bile adres aynı kalır.
- **Hemen — sslip.io (hesap yok):** IP `1.2.3.4` ise `1-2-3-4.sslip.io`. IP değişirse adres de değişir.

## 4. Kurulum (bilgisayarından)
```
scp -i C:\Users\manis\.ssh\oracle.key deploy\oracle\kurulum.sh ubuntu@IP:
ssh -i C:\Users\manis\.ssh\oracle.key ubuntu@IP "sh kurulum.sh"
```
Betik Docker'ı kurar, sunucu güvenlik duvarında 80/443'ü açar, repo için **salt okunur deploy key** üretip gösterir
(GitHub → repo → *Settings → Deploy keys → Add*, *Allow write access* kapalı), repoyu klonlar ve GitHub Actions için yalnızca
yayın betiğini çalıştırabilen ayrı bir anahtar üretir.

## 5. Ayarlar
Sunucuda `~/sahne-arkasi/deploy/oracle/.env` dosyasını doldur (`nano` ile). Değerlerin çoğunu Render panelinden
(*sahne-arkasi → Environment*) aynen kopyala: `DJANGO_SECRET_KEY`, `DATABASE_URL`, varsa `SA_VAPID_*`, `SA_ANDROID_*`,
`SA_DEMO_YUKLE` / `DEMO_PAROLA` / `SA_ZIYARETCI_MODU`, e-posta ayarları. `SITE_HOST` 3. adımdaki ad.

Sonra oturumu kapatıp yeniden bağlan (docker grubu için) ve başlat:
```
sh ~/sahne-arkasi/deploy/oracle/guncelle.sh
```
Kontrol: `https://SITE_HOST/saglik/` → `{"durum": "ok"}`. İlk açılışta sertifika alınırken birkaç saniye sürebilir.

## 6. Otomatik yayın (GitHub)
GitHub → repo → *Settings → Secrets and variables → Actions → New repository secret*:

| Secret | Değer |
|---|---|
| `ORACLE_HOST` | sunucunun IP'si |
| `ORACLE_SSH_KEY` | sunucuda `cat ~/.ssh/gha_yayin` çıktısı (ekledikten sonra sunucuda `rm ~/.ssh/gha_yayin`) |
| `ORACLE_KNOWN_HOSTS` | bilgisayarında `ssh-keyscan -t ed25519 IP` çıktısı |

Deneme: *Actions → Oracle yayını → Run workflow*. Bu anahtar sunucuda yalnızca `guncelle.sh`'yi çalıştırabilir.

## 7. Geçişten sonra
- Yeni adres çalışınca Render'da servisi **Suspend** et (bir hafta yedek olarak dursun, sonra sil).
- **Android uygulaması** `sahne-arkasi.onrender.com`'u açacak şekilde derlendi: yeni adresle yeniden derlenmeli ve
  `SA_ANDROID_*` yeni sunucuda tanımlı olmalı.
- Telefona kurulmuş web uygulaması ve bildirim abonelikleri eski adrese bağlıdır: yeni adresten yeniden kurulmalı.
- Neon'un ücretsiz veritabanı 5 dakika boşta kalınca uyur; ondan sonraki ilk sayfa ~1 sn gecikebilir (sunucu uyumaz).

## Bakım
- Güvenlik güncellemeleri: `unattended-upgrades` açık. Arada `sudo apt upgrade && sudo reboot`.
- Günlükler: `cd ~/sahne-arkasi/deploy/oracle && docker compose logs -f web`
- Yüklenen dosyaların yedeği: `docker run --rm -v oracle_media:/m -v $HOME:/y alpine tar czf /y/media-yedek.tgz -C /m .`
- Veritabanı yedeği Neon'da (ücretsiz planda geri yükleme penceresi kısa; önemli değişikliklerden önce `pg_dump` al).
