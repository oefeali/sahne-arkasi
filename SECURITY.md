# Security Policy / Güvenlik Politikası

## Supported versions

Only the latest release on the `main` branch receives security fixes.

## Reporting a vulnerability

Please **do not open a public issue** for security problems.

Use GitHub's private reporting: **Security → Report a vulnerability** on this repository
(<https://github.com/oefeali/sahne-arkasi/security/advisories/new>).
Include what you found, how to reproduce it, and the impact you expect. You will get an acknowledgement, and we will keep you informed until
it is fixed and released. Please allow a reasonable time to fix the issue before disclosing it publicly.

## What is in scope

- Access across troupes (tenants) or roles (privilege escalation)
- Authentication/session weaknesses, CSRF, XSS, injection, open redirects
- Unauthorized access to uploaded files or calendar feeds
- Information disclosure (e.g. e-mail addresses, private notes)

## Built-in protections (summary)

Server-enforced roles per troupe · tenant-scoped querysets and forms · validated private file storage (attachment-only delivery) ·
login / invite-code / password-reset throttling · CSRF on all state changes, POST-only logout · fail-closed production settings with
HTTPS/HSTS/secure cookies · `check --deploy` enforced in CI. Details: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

## Deployment hygiene

Keep `DJANGO_SECRET_KEY` secret, run behind HTTPS, keep dependencies updated (Dependabot is enabled), never run `demo_veri --zorla` on a
site that holds real data, and use a shared cache for rate limits when running multiple workers.
