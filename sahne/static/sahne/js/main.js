/* SAHNE ARKASI — vanilla JS etkileşimleri
   - Yaklaşan prova hatırlatma modalını oturum başına bir kez açar
   - Provaya kalan süreyi canlı hesaplar
   - Django mesajlarını otomatik kapanan toast'lara dönüştürür
   - Tarayıcı bildirimleri (Web Notifications API)
   - data-onay: form göndermeden önce onay ister; data-kopyala: panoya kopyalar
   - Karakter ağacı: arama, "yalnızca benimkiler", dal daraltma
*/
(function () {
    'use strict';

    document.addEventListener('DOMContentLoaded', function () {
        otomatikHatirlatma();
        geriSayimlariBaslat();
        toastlariBaslat();
        aktifNavIsaretle();
        bildirimDugmesiniBagla();
        tarayiciBildirimleriGoster();
        onayFormlariniBagla();
        kopyalaDugmeleriniBagla();
        karakterAgaciniBagla();
        sahneKadrosunuBagla();
        sohbetiBagla();
        uygulamayiBagla();
        baglantiyiIzle();
    });

    /* --- Yerel tarih anahtarı (UTC değil): gün değişimi yerel saate göre --- */
    function yerelTarih() {
        var d = new Date();
        var ay = String(d.getMonth() + 1).padStart(2, '0');
        var gun = String(d.getDate()).padStart(2, '0');
        return d.getFullYear() + '-' + ay + '-' + gun;
    }

    /* --- Tarayıcı bildirimi (Web Notifications API) --- */
    function yaklasanVeriOku() {
        var el = document.getElementById('yaklasan-prova-veri');
        if (!el) { return []; }
        try { return JSON.parse(el.textContent) || []; }
        catch (e) { return []; }
    }

    function bildirimDugmesiniBagla() {
        var dugme = document.getElementById('bildirimIzin');
        var metin = document.getElementById('bildirimIzinMetin');
        if (!dugme) { return; }

        if (!('Notification' in window)) {
            if (metin) { metin.textContent = 'Tarayıcı bildirimi desteklenmiyor'; }
            dugme.classList.add('disabled');
            return;
        }

        function etiketGuncelle() {
            if (!metin) { return; }
            if (Notification.permission === 'granted') {
                metin.textContent = 'Tarayıcı bildirimleri açık ✓';
            } else if (Notification.permission === 'denied') {
                metin.textContent = 'Bildirimler engelli (tarayıcı ayarı)';
            } else {
                metin.textContent = 'Tarayıcı bildirimlerini aç';
            }
        }
        etiketGuncelle();

        dugme.addEventListener('click', function () {
            if (Notification.permission === 'default') {
                Notification.requestPermission().then(function (izin) {
                    etiketGuncelle();
                    if (izin === 'granted') {
                        new Notification('SAHNE ARKASI', { body: 'Prova hatırlatmaları artık açık.' });
                        tarayiciBildirimleriGoster();
                    }
                });
            } else if (Notification.permission === 'granted') {
                new Notification('SAHNE ARKASI', {
                    body: 'Bildirimler zaten açık. Yaklaşan provalar zilde listelenir.',
                });
            }
            // 'denied' durumunda kullanıcı tarayıcı ayarından açmalı (etiket bilgilendiriyor)
        });
    }

    function tarayiciBildirimleriGoster() {
        if (!('Notification' in window) || Notification.permission !== 'granted') { return; }
        var bugun = yerelTarih();
        yaklasanVeriOku().forEach(function (p) {
            // Her prova için günde yalnızca bir kez bildir
            var anahtar = 'sa_bildirim_' + p.id + '_' + bugun;
            try {
                if (localStorage.getItem(anahtar)) { return; }
            } catch (e) { /* depolama kapalı: her seferinde bildirmek yerine sessiz kal */ return; }
            var tarih = new Date(p.baslangic);
            var saatStr = tarih.toLocaleString('tr-TR', { day: '2-digit', month: 'long', hour: '2-digit', minute: '2-digit' });
            var bildirim = new Notification('Yaklaşan Prova: ' + p.baslik, {
                body: saatStr + (p.yer ? ' · ' + p.yer : ''),
                tag: 'sa-prova-' + p.id,
            });
            bildirim.onclick = function () { window.focus(); window.location.href = p.url; };
            try { localStorage.setItem(anahtar, '1'); } catch (e) { /* yoksay */ }
        });
    }

    /* --- Hatırlatma modalı: oturum başına yalnızca bir kez aç --- */
    function otomatikHatirlatma() {
        var modalEl = document.getElementById('hatirlatmaModal');
        if (!modalEl || typeof bootstrap === 'undefined') { return; }
        var anahtar = 'sa_hatirlatma_gosterildi';
        try {
            if (sessionStorage.getItem(anahtar)) { return; }
            sessionStorage.setItem(anahtar, '1');
        } catch (e) { /* depolama kapalı: modal yine de bir kez açılır */ }
        new bootstrap.Modal(modalEl).show();
    }

    /* --- Provaya kalan süre (canlı) --- */
    function geriSayimlariBaslat() {
        var ogeler = document.querySelectorAll('[data-prova-baslangic]');
        if (!ogeler.length) { return; }

        function guncelle() {
            var simdi = Date.now();
            ogeler.forEach(function (oge) {
                var hedef = new Date(oge.getAttribute('data-prova-baslangic')).getTime();
                if (isNaN(hedef)) { return; }
                var fark = hedef - simdi;
                if (fark <= 0) {
                    oge.textContent = 'Başladı / geçti';
                    oge.classList.add('text-muted');
                    return;
                }
                var gun = Math.floor(fark / 86400000);
                var saat = Math.floor((fark % 86400000) / 3600000);
                var dakika = Math.floor((fark % 3600000) / 60000);
                var metin = (gun > 0 ? gun + ' gün ' : '') + saat + ' saat ' + dakika + ' dk';
                oge.textContent = metin + ' kaldı';
            });
        }
        guncelle();
        setInterval(guncelle, 60000);
    }

    /* --- Django mesajları -> Bootstrap toast --- */
    function toastlariBaslat() {
        var toastlar = document.querySelectorAll('.sa-toast-wrap .toast');
        if (!toastlar.length || typeof bootstrap === 'undefined') { return; }
        toastlar.forEach(function (t) {
            new bootstrap.Toast(t, { delay: 6000 }).show();
        });
    }

    /* --- Geçerli sayfaya göre navbar bağlantısını işaretle --- */
    function aktifNavIsaretle() {
        var yol = window.location.pathname;
        document.querySelectorAll('.sa-navbar .nav-link[href]').forEach(function (link) {
            var href = link.getAttribute('href');
            if (href && href !== '/' && yol.indexOf(href) === 0) {
                link.classList.add('active');
                link.setAttribute('aria-current', 'page');
            }
        });
    }

    /* --- data-onay: yıkıcı/geri alınamaz form gönderimlerinde onay iste --- */
    function onayFormlariniBagla() {
        // Belge düzeyinde: sonradan eklenen formlar (ör. yoklamayla gelen sohbet mesajları) da onay ister
        document.addEventListener('submit', function (olay) {
            var form = olay.target;
            if (form.matches('form[data-onay]') && !window.confirm(form.getAttribute('data-onay'))) {
                olay.preventDefault();
            }
        });
    }

    /* --- data-kopyala: hedef girdinin değerini panoya kopyala --- */
    function kopyalaDugmeleriniBagla() {
        document.querySelectorAll('[data-kopyala]').forEach(function (dugme) {
            dugme.addEventListener('click', function () {
                var hedef = document.querySelector(dugme.getAttribute('data-kopyala'));
                if (!hedef) { return; }
                var eski = dugme.textContent;
                function tamam() {
                    dugme.textContent = 'Kopyalandı ✓';
                    setTimeout(function () { dugme.textContent = eski; }, 1800);
                }
                if (navigator.clipboard && window.isSecureContext) {
                    navigator.clipboard.writeText(hedef.value).then(tamam);
                } else {
                    hedef.select();
                    try { document.execCommand('copy'); tamam(); } catch (e) { /* yoksay */ }
                }
            });
        });
    }

    /* --- Karakter ağacı: arama, "yalnızca benimkiler", dal daraltma --- */
    function karakterAgaciniBagla() {
        var ara = document.getElementById('agacAra');
        if (!ara) { return; }
        var benim = document.getElementById('sadeceBenim');
        var bos = document.getElementById('agacBos');
        var yapraklar = document.querySelectorAll('[data-karakter]');
        var dallar = document.querySelectorAll('[data-dal]');

        function filtrele() {
            var q = ara.value.trim().toLowerCase();
            var sadeceBenim = benim && benim.checked;
            var gorunen = 0;
            yapraklar.forEach(function (y) {
                var uygun = (!q || y.getAttribute('data-karakter').indexOf(q) !== -1) &&
                            (!sadeceBenim || y.hasAttribute('data-benim'));
                y.classList.toggle('sa-gizli', !uygun);
                if (uygun) { gorunen++; }
            });
            dallar.forEach(function (d) {
                var var_mi = d.querySelector('[data-karakter]:not(.sa-gizli)');
                d.classList.toggle('sa-gizli', !var_mi);
            });
            document.querySelectorAll('[data-agac-oyun]').forEach(function (oyun) {
                oyun.classList.toggle('sa-gizli', !oyun.querySelector('[data-karakter]:not(.sa-gizli)'));
            });
            if (bos) { bos.classList.toggle('d-none', gorunen > 0); }
        }

        ara.addEventListener('input', filtrele);
        if (benim) { benim.addEventListener('change', filtrele); }
        var kapat = document.getElementById('dallariKapat');
        var ac = document.getElementById('dallariAc');
        if (kapat) { kapat.addEventListener('click', function () { dallar.forEach(function (d) { d.open = false; }); }); }
        if (ac) { ac.addEventListener('click', function () { dallar.forEach(function (d) { d.open = true; }); }); }
    }

    /* --- Prova formu: seçilen sahnede konuşanların oyuncularını işaretle (GR-01) --- */
    function sahneKadrosunuBagla() {
        var secim = document.getElementById('sahneSec');
        var senaryo = document.getElementById('id_senaryo');
        var veriEl = document.getElementById('sahne-verisi');
        if (!secim || !senaryo || !veriEl) { return; }
        var veri;
        try { veri = JSON.parse(veriEl.textContent) || {}; }
        catch (e) { return; }
        var kutu = document.getElementById('sahneKutu');
        var bilgi = document.getElementById('sahneBilgi');
        var varsayilan = bilgi.textContent;
        var secili = secim.getAttribute('data-secili') || '';   // kayıtlı sahne (düzenleme formu)

        function sahneler() { return veri[senaryo.value] || []; }

        function doldur() {
            secim.length = 1;   // yalnızca "Sahne seçin…" kalsın
            sahneler().forEach(function (s) { secim.add(new Option(s.baslik, s.baslik)); });
            if (secili) {
                // Senaryodaki başlık sonradan değişmiş olsa bile kayıtlı sahne kaybolmaz
                if (!sahneler().some(function (s) { return s.baslik === secili; })) { secim.add(new Option(secili, secili)); }
                secim.value = secili;
            }
            kutu.classList.toggle('d-none', secim.options.length < 2);
            bilgi.textContent = varsayilan;
        }

        secim.addEventListener('change', function () {
            var s = sahneler().filter(function (x) { return x.baslik === secim.value; })[0];
            if (!s) { bilgi.textContent = varsayilan; return; }
            var yeni = 0;
            s.oyuncular.forEach(function (id) {
                var kutucuk = document.querySelector('input[name="katilimcilar"][value="' + Number(id) + '"]');
                if (kutucuk && !kutucuk.checked) { kutucuk.checked = true; yeni++; }
            });
            var mesaj = s.oyuncular.length
                ? 'Bu sahnenin ' + s.oyuncular.length + ' oyuncusu işaretli (' + yeni + ' yeni).'
                : 'Bu sahnede işaretlenecek oyuncu yok.';
            if (s.oyuncusuz.length) { mesaj += ' Oyuncusu atanmamış: ' + s.oyuncusuz.join(', ') + '.'; }
            bilgi.textContent = mesaj;
        });
        senaryo.addEventListener('change', function () { secili = ''; doldur(); });   // sahne eski senaryoya aitti
        doldur();
    }

    /* --- Topluluk sohbeti: yeni mesajları yokla, sayfayı yenilemeden gönder (GR-02) --- */
    function sohbetiBagla() {
        var liste = document.getElementById('sohbetListe');
        if (!liste) { return; }
        var form = document.getElementById('sohbetFormu');
        var bos = document.getElementById('sohbetBos');
        var adres = liste.getAttribute('data-yeni-url');
        var son = liste.getAttribute('data-son');
        var bekliyor = false, yeniden = false;

        function sonaKaydir() { liste.scrollTop = liste.scrollHeight; }

        function yokla(asagiKaydir) {
            if (bekliyor) { yeniden = yeniden || asagiKaydir; return; }
            if (document.visibilityState !== 'visible') { return; }
            bekliyor = true;
            fetch(adres + '?sonra=' + encodeURIComponent(son), { headers: { 'Accept': 'application/json' } })
                .then(function (r) { return r.ok ? r.json() : null; })
                .then(function (veri) {
                    if (!veri || !veri.html) { return; }
                    var alttaydi = liste.scrollHeight - liste.scrollTop - liste.clientHeight < 80;
                    liste.insertAdjacentHTML('beforeend', veri.html);   // sunucu şablonunda kaçırılmış HTML
                    son = veri.son;
                    if (bos) { bos.classList.add('d-none'); }
                    if (alttaydi || asagiKaydir) { sonaKaydir(); }
                })
                .catch(function () { /* bağlantı yok: sonraki turda yeniden denenir */ })
                .then(function () {
                    bekliyor = false;
                    if (yeniden) { yeniden = false; yokla(true); }
                });
        }

        sonaKaydir();
        setInterval(yokla, 5000);
        document.addEventListener('visibilitychange', function () { yokla(false); });

        if (!form) { return; }   // ziyaretçi: yalnızca okur
        var alan = form.querySelector('textarea');
        form.addEventListener('submit', function (olay) {
            olay.preventDefault();
            if (!alan.value.trim()) { return; }
            // Başarı = sunucunun yönlendirmesi; aksi hâlde (hız sınırı, çok uzun) normal gönderim hatayı gösterir
            fetch(form.action, { method: 'POST', body: new FormData(form), redirect: 'manual' })
                .then(function (r) {
                    if (r.type !== 'opaqueredirect') { form.submit(); return; }
                    alan.value = '';
                    yokla(true);
                })
                .catch(function () { form.submit(); });
        });
        // Klavyeli cihazda Enter gönderir, Shift+Enter yeni satır; dokunmatikte Enter yeni satırdır
        if (window.matchMedia('(pointer: fine)').matches) {
            alan.addEventListener('keydown', function (olay) {
                if (olay.key === 'Enter' && !olay.shiftKey && !olay.isComposing) {
                    olay.preventDefault();
                    form.requestSubmit();
                }
            });
        }
    }

    /* --- Uygulama (PWA): servis çalışanı ve "Uygulamayı yükle" (GR-03) --- */
    /* --- Bağlantı göstergesi: çevrimdışı olunca uyarır, geri gelince kısa süre haber verir --- */
    function baglantiyiIzle() {
        var alan = document.getElementById('baglantiDurumu');
        if (!alan) { return; }
        var zamanlayici = null;
        function goster(metin, sinif) {
            clearTimeout(zamanlayici);
            var mesaj = document.createElement('span');
            mesaj.className = 'sa-baglanti-mesaj ' + sinif;
            mesaj.textContent = metin;
            alan.replaceChildren(mesaj);
        }
        function koptu() { goster('Bağlantı yok — sayfalar açılmayabilir', 'sa-baglanti-yok'); }
        window.addEventListener('offline', koptu);
        window.addEventListener('online', function () {
            goster('Bağlantı geri geldi', 'sa-baglanti-var');
            zamanlayici = setTimeout(function () { alan.replaceChildren(); }, 4000);
        });
        if (navigator.onLine === false) { koptu(); }
    }

    function uygulamayiBagla() {
        if ('serviceWorker' in navigator) {
            navigator.serviceWorker.register('/sw.js').catch(function () { /* desteklenmiyor: site yine çalışır */ });
        }
        // Kurulu uygulamanın simgesinde okunmamış mesaj sayısı (App Badging API, destekleyen tarayıcılarda)
        if ('setAppBadge' in navigator) {
            var okunmamis = Number(document.body.getAttribute('data-okunmamis') || 0);
            (okunmamis ? navigator.setAppBadge(okunmamis) : navigator.clearAppBadge()).catch(function () {});
        }
        var kurulu = window.matchMedia('(display-mode: standalone)').matches || window.navigator.standalone === true;
        var dugme = document.getElementById('uygulamaYukle');
        if (kurulu || !dugme) { return; }

        // Paneldeki kurulum daveti; kapatılınca bu tarayıcıda bir daha gösterilmez
        var kart = document.getElementById('kurulumDaveti');
        var kartKur = document.getElementById('kurulumKur');
        var ANAHTAR = 'sa-kurulum-kapatildi';
        var kapatildi = false;
        try { kapatildi = localStorage.getItem(ANAHTAR) === '1'; } catch (e) { /* depolama kapalı: yine göster */ }
        function daveti(ac) { if (kart && !kapatildi) { kart.hidden = !ac; } }

        var istem = null;
        function gizle() { dugme.classList.add('d-none'); daveti(false); }
        function kur() {
            if (!istem) { return; }
            istem.prompt();
            istem.userChoice.then(function () { istem = null; gizle(); });
        }
        window.addEventListener('beforeinstallprompt', function (olay) {
            olay.preventDefault();          // tarayıcının kendi şeridi yerine alt bilgideki düğme ve davet
            istem = olay;
            dugme.classList.remove('d-none');
            if (kartKur) { kartKur.hidden = false; }
            daveti(true);
        });
        dugme.addEventListener('click', kur);
        if (kartKur) { kartKur.addEventListener('click', kur); }
        window.addEventListener('appinstalled', gizle);
        var kapat = document.getElementById('kurulumKapat');
        if (kart && kapat) {
            kapat.addEventListener('click', function () {
                kart.hidden = true;
                kapatildi = true;
                try { localStorage.setItem(ANAHTAR, '1'); } catch (e) { /* yoksay */ }
            });
        }

        // iPhone/iPad'de kurulum istemi yoktur: Paylaş menüsünü hatırlat
        if (/iphone|ipad|ipod/i.test(navigator.userAgent)) {
            var ios = document.getElementById('iosYukle');
            var kartIos = document.getElementById('kurulumIos');
            if (ios) { ios.classList.remove('d-none'); }
            if (kartIos) { kartIos.hidden = false; }
            daveti(true);
        }
    }
})();
