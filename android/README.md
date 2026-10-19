# Android app (TWA)

Sahne Arkası on Android is a **Trusted Web Activity**: a small `.apk` that opens https://sahne-arkasi.onrender.com full-screen in
the phone's Chrome, with its own icon, splash screen, app shortcuts and notifications. There is no second code base — every change
to the site is in the app at once. Built with [Bubblewrap](https://github.com/GoogleChromeLabs/bubblewrap) (GR-03 milestone 2).

| | |
|---|---|
| Package | `com.oefeali.sahnearkasi` (permanent — the Play Store knows the app by it) |
| Version | 1.0.0 (`appVersionCode` 1) |
| Android | 7.0 (API 24) and newer; targets API 36 |
| Signing certificate SHA-256 | `86:D7:68:68:7F:CF:F4:34:46:00:FC:62:22:7E:A8:5B:B5:8B:D3:06:66:17:C4:EC:78:56:85:46:0B:41:C6:C2` |

## Make the app full-screen (once, on the server)
Android shows the site without an address bar only after the site vouches for the app at `/.well-known/assetlinks.json`. Set on
Render → Environment, then redeploy:

```
SA_ANDROID_PAKET=com.oefeali.sahnearkasi
SA_ANDROID_SHA256=86:D7:68:68:7F:CF:F4:34:46:00:FC:62:22:7E:A8:5B:B5:8B:D3:06:66:17:C4:EC:78:56:85:46:0B:41:C6:C2
```

Until then the app still works, with a thin address bar on top. If the app is ever uploaded to Google Play with *Play App Signing*,
add Play's certificate fingerprint to `SA_ANDROID_SHA256` too (comma-separated).

## Build
The signing key (`sahne-arkasi.keystore`) and its password are **not** in this repository. Keep a backup: without the key no update
can be published for the same package.

Build folder layout (outside the repo):

```
<build>/
  bubblewrap/      npm install --prefix bubblewrap @bubblewrap/cli@1.27.0
  imza/            sahne-arkasi.keystore  (+ the password, kept privately)
  proje-olustur.js copy of android/proje-olustur.js
  proje/           generated Android project (do not edit by hand)
```

1. JDK 17 and the Android SDK command-line tools with `build-tools;36.1.0` and `platforms;android-36`.
   `~/.bubblewrap/config.json` holds `jdkPath` and `androidSdkPath`.
2. `node proje-olustur.js` — regenerates `proje/` from the live web manifest (name, colours, icons, shortcuts) with the package
   name, version and key set in the script; it also writes `manifest-checksum.txt`, so the next step asks nothing.
3. In `proje/`, with `BUBBLEWRAP_KEYSTORE_PASSWORD` and `BUBBLEWRAP_KEY_PASSWORD` set:
   `node ../bubblewrap/node_modules/@bubblewrap/cli/bin/bubblewrap.js build --skipPwaValidation`
   → `app-release-signed.apk` (install directly) and `app-release-bundle.aab` (Google Play).
4. Check: `apksigner verify --print-certs app-release-signed.apk` must show the fingerprint above.

For a new release raise `appVersionCode` (and `appVersionName`) in the script; Android refuses to install a lower or equal code over
an installed app.

### Windows pitfalls met on the first build
- Bubblewrap 1.27 expects `<sdk>/bin/sdkmanager.bat`; the current SDK puts it in `<sdk>/cmdline-tools/latest/bin` → a directory
  junction `<sdk>/bin` → `cmdline-tools/latest/bin` satisfies the check (build tools are installed with the real `sdkmanager`).
- `jdkPath` must not contain spaces (Bubblewrap runs `java.exe` unquoted for signing) → point it at a junction such as
  `<build>/jdk` → `C:\Program Files\Eclipse Adoptium\jdk-17…`.
- If `gradlew.bat` "is not recognized", the shell does not search the current folder → put `proje/` on `PATH` for the build.
- `minSdkVersion` must be 24: `androidbrowserhelper` 2.7 no longer supports Android 5–6.

## Install on a phone (without the store)
Copy `app-release-signed.apk` to the phone (USB, Drive, e-mail to yourself), open it, allow *Install unknown apps* for the app that
opened it, then install. Chrome must be installed and up to date. Notifications appear as *Sahne Arkası* notifications once they
are switched on in the bell menu.
