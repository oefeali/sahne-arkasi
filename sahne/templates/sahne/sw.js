/* SAHNE ARKASI — servis çalışanı (GR-03).
   Sayfalar ASLA önbelleğe alınmaz (kişiye özeldir); yalnızca statik dosyalar ve
   çevrimdışı sayfası saklanır. Bağlantı yoksa sayfa yerine çevrimdışı sayfası gösterilir. */
'use strict';

var AYAR = {{ ayar|safe }};
var ONBELLEK = 'sahne-' + AYAR.surum;
var OZETLI = /\.[0-9a-f]{12}\.[a-z0-9]+$/;   // içerik özetli ad (ManifestStaticFilesStorage): hiç değişmez

self.addEventListener('install', function (olay) {
    olay.waitUntil(
        caches.open(ONBELLEK)
            .then(function (c) { return c.addAll([AYAR.cevrimdisi].concat(AYAR.statikler)); })
            .then(function () { return self.skipWaiting(); })
    );
});

self.addEventListener('activate', function (olay) {
    olay.waitUntil(
        caches.keys()
            .then(function (adlar) {
                return Promise.all(adlar.filter(function (ad) { return ad !== ONBELLEK; })
                    .map(function (ad) { return caches.delete(ad); }));
            })
            .then(function () { return self.clients.claim(); })
    );
});

function onbellekten(istek) {
    return caches.match(istek).then(function (kayit) { return kayit || Response.error(); });
}

self.addEventListener('fetch', function (olay) {
    var istek = olay.request;
    if (istek.method !== 'GET') { return; }
    var url = new URL(istek.url);
    if (url.origin !== self.location.origin) { return; }

    if (istek.mode === 'navigate') {
        olay.respondWith(fetch(istek).catch(function () { return onbellekten(AYAR.cevrimdisi); }));
        return;
    }
    if (url.pathname.indexOf(AYAR.statik) !== 0) { return; }   // JSON, dosya indirme vb.: tarayıcıya bırak

    if (OZETLI.test(url.pathname)) {
        olay.respondWith(caches.match(istek).then(function (kayit) {
            return kayit || fetch(istek).then(function (yanit) {
                if (yanit.ok) {
                    var kopya = yanit.clone();
                    caches.open(ONBELLEK).then(function (c) { c.put(istek, kopya); });
                }
                return yanit;
            });
        }));
    } else {
        // Özetsiz ad (geliştirme ortamı): her zaman ağdan, bağlantı yoksa önbellekten
        olay.respondWith(fetch(istek).catch(function () { return onbellekten(istek); }));
    }
});
