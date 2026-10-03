# Third-party notices / Üçüncü taraf bileşenler

SAHNE ARKASI's own code is MIT-licensed (see [LICENSE](LICENSE)). The front-end assets below are
bundled unmodified (except that trailing `sourceMappingURL` comments were removed from the Bootstrap
minified files so that Django's hashed static-file storage can process them) under `sahne/static/sahne/vendor/`.
They are self-hosted, so the running app makes **no requests to third-party CDNs**.

| Component | Version | License | Source |
|-----------|---------|---------|--------|
| Bootstrap (CSS + JS bundle) | 5.3.3 | MIT | <https://getbootstrap.com/> · npm `bootstrap` |
| Bootstrap Icons | 1.11.3 | MIT | <https://icons.getbootstrap.com/> · npm `bootstrap-icons` |
| Cinzel | via Fontsource | SIL OFL 1.1 | <https://fontsource.org/fonts/cinzel> |
| Cormorant Garamond | via Fontsource | SIL OFL 1.1 | <https://fontsource.org/fonts/cormorant-garamond> |
| Crimson Pro | via Fontsource | SIL OFL 1.1 | <https://fontsource.org/fonts/crimson-pro> |
| Inter (variable) | via Fontsource | SIL OFL 1.1 | <https://fontsource.org/fonts/inter> |

Python dependencies (Django, Gunicorn, WhiteNoise, psycopg, dj-database-url, python-dotenv) are installed
from PyPI and keep their own licenses (BSD / MIT / LGPL).

The demo scripts in `sahne/demo_icerik.py` are original, fictional works written for this project.
