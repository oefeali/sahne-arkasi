# Plan: Android APK — the app installs without a store

**Source PRD**: [GR-03](../REQUIREMENTS.md#gr-03--installable-mobile-app) milestone 2
**Complexity**: Small in the repo (build recipe + docs; the site already serves `/.well-known/assetlinks.json`), large in tooling
(Bubblewrap, Android SDK — downloads approved by the maintainer on 2026-10-19, together with the SDK licence)

**Sprint goal:** an installable, signed `.apk` that opens the site full-screen, with the app's icon, shortcuts and notifications.

## Backlog
| # | Item | Done when |
|---|---|---|
| 1 | Tooling outside the repo: Bubblewrap CLI 1.27.0, SDK command-line tools (SHA-256 checked), build-tools 36.1.0, platform 36 | `bubblewrap build` runs |
| 2 | Signing key: RSA 4096, 30 years, random password; kept outside the repo, the maintainer keeps a backup | `keytool -list` shows it |
| 3 | Project generated from the live web manifest without prompts (`android/proje-olustur.js`): package `com.oefeali.sahnearkasi`, notifications on, min API 24 | `android/twa-manifest.json` in the repo |
| 4 | Signed APK + App Bundle | `apksigner verify` passes; certificate fingerprint equals the key's |
| 5 | Docs: build recipe and pitfalls (`android/README.md`), asset-links settings, README install line, ARCHITECTURE, CHANGELOG | Docs updated |

## Verification (2026-10-20)
`app-release-signed.apk` 1.14 MB, `app-release-bundle.aab` 1.2 MB. `apksigner verify`: valid, APK Signature Scheme v2 and v3;
signer `CN=Efe Ali Ocakli, O=Sahne Arkasi, C=TR`, SHA-256 `86:D7:68:…:C6:C2`, identical to `keytool -list` on the key. `aapt2 dump
badging`: package `com.oefeali.sahnearkasi`, version 1.0.0 (code 1), target API 36, label *Sahne Arkası*, permission
`POST_NOTIFICATIONS`. **Not checked:** running on a phone or emulator (no device here; an emulator image is another ~1 GB download),
full-screen verification (needs `SA_ANDROID_PAKET` / `SA_ANDROID_SHA256` on Render first).
