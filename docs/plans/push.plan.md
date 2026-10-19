# Plan: Push notifications — chat messages and rehearsal reminders reach a closed app

**Source PRD**: [GR-02](../REQUIREMENTS.md#gr-02--troupe-group-chat) milestone 3 and [GR-03](../REQUIREMENTS.md#gr-03--installable-mobile-app)
milestone 3
**Complexity**: Medium (one model + migration, one new dependency `pywebpush` — download approved by the maintainer on 2026-10-19)

**Sprint goal:** a member who switched notifications on gets a phone notification for a new troupe message and for a rehearsal
reminder, even when the app is closed.

## Backlog
| # | Item | Done when |
|---|---|---|
| 1 | `BildirimAboneligi` model (user, endpoint, keys), cascade on account deletion, admin | Tests: unique endpoint, deleted with the user |
| 2 | Settings `SA_VAPID_ACIK` / `SA_VAPID_GIZLI` / `SA_VAPID_ILETISIM`; feature off while a key is missing; `bildirim_anahtari` command prints a fresh key pair | Tests: off without keys; command output decodes to a P-256 pair |
| 3 | Subscribe / unsubscribe endpoints (JSON, CSRF, login; guests refused); endpoint must be `https` on a known push service (SSRF guard); at most 10 devices per user | Tests: valid, malformed, foreign host, `http`, guest, other user's endpoint, cap |
| 4 | `bildirim.gonder()`: sends to every device of the given users; 404/410 removes the dead subscription; other errors are logged, never raised | Tests with `webpush` mocked: payload, claims, cleanup, error |
| 5 | Chat: a new message notifies the other members in the background (after commit); author and guests excluded | Tests: recipients, payload, no call when off |
| 6 | Rehearsal reminder command also pushes; one `Hatirlatma` per person still prevents repeats; members without e-mail get the push | Tests: push-only member, no repeat, dry-run sends nothing |
| 7 | Service worker shows the notification and opens/focuses the same-origin URL on tap | Template test for both listeners and the origin check |
| 8 | Profile card "Bildirimler": on/off for this device, unsupported/denied/iPhone messages; no inline script (CSP) | Template + script tests; browser check |
| 9 | Privacy page, `.env.example`, README rows, ARCHITECTURE, CHANGELOG, requirement status | Docs updated |

## Design notes
- **SSRF:** the server POSTs to the endpoint a browser gives it, so only `https` URLs on `fcm.googleapis.com`,
  `*.push.services.mozilla.com`, `*.push.apple.com` and `*.notify.windows.com` are accepted.
- **Payload privacy:** the content is end-to-end encrypted (RFC 8291); the push service sees only size and timing. The lock screen
  shows the author and the first 120 characters of the message — said on the privacy page.
- **Background sending:** chat sends in a thread started after the transaction commits, so posting a message never waits for push
  services; the thread closes its database connection.
- **Reminders in production** depend on `prova_hatirlat` being scheduled (Render Cron Job is a paid feature) — not solved here.
- **Several troupes:** a chat notification opens `/sohbet/`, which shows the *active* troupe; a member of two troupes may land in the
  other one's chat. Acceptable for now (most members have one troupe).

## Verification (2026-10-20)
All nine backlog items are done: 37 new tests, 697 in total, `bildirim.py` 100 % covered, ruff clean. End to end in a real Chrome
(fresh profile, notifications allowed, local server with a throw-away key pair): *aylin* switched notifications on and Chrome
subscribed at `fcm.googleapis.com`; *deniz* wrote in the chat; the notification arrived through FCM and the service worker showed
"Kandil Sahne Topluluğu · Sohbet — Deniz Arıkan: …" with tag `sohbet-1` and URL `/sohbet/`; logging out unsubscribed the device, and
the next push to it returned 404/410 and deleted the server record. In automated Chrome without a pre-granted permission the request
is denied and the button reads "Bildirimler engelli (tarayıcı ayarı)". **Not checked:** a real Android phone or an iPhone home-screen
app, and the production keys (they are set on Render by the maintainer).
