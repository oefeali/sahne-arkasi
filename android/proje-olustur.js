// Sahne Arkası TWA projesini canlı sitenin web manifestinden üretir (Bubblewrap core API, soru sormadan).
// Derleme klasörüne kopyalanır; yanında bubblewrap/ (npm) ve imza/ (anahtar) bulunur — bkz. android/README.md.
const path = require('path');
const fs = require('fs');
const crypto = require('crypto');
const { TwaManifest, TwaGenerator, ConsoleLog } = require('./bubblewrap/node_modules/@bubblewrap/core');

(async () => {
    const hedef = path.join(__dirname, 'proje');
    fs.mkdirSync(hedef, { recursive: true });
    const m = await TwaManifest.fromWebManifest('https://sahne-arkasi.onrender.com/manifest.webmanifest');
    Object.assign(m, {
        packageId: 'com.oefeali.sahnearkasi',
        name: 'Sahne Arkası',
        launcherName: 'Sahne Arkası',
        appVersionName: '1.0.0',
        appVersionCode: 1,
        enableNotifications: true,        // Web Push bildirimleri Android bildirimi olarak gösterilsin
        minSdkVersion: 24,                // androidbrowserhelper 2.7 en az Android 7.0 ister
        signingKey: { path: path.join(__dirname, 'imza', 'sahne-arkasi.keystore'), alias: 'sahne' },
    });
    await new TwaGenerator().createTwaProject(hedef, m, new ConsoleLog('olustur'));
    const dosya = path.join(hedef, 'twa-manifest.json');
    await m.saveToFile(dosya);
    // build komutu bu dosya yoksa "proje güncellensin mi?" diye sorar
    fs.writeFileSync(path.join(hedef, 'manifest-checksum.txt'),
        crypto.createHash('sha1').update(fs.readFileSync(dosya)).digest('hex'));
    console.log('proje hazir:', hedef);
})().catch((h) => { console.error('HATA', h); process.exit(1); });
