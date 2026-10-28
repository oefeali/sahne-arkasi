#!/bin/sh
# Son main'i çeker ve yeniden yayınlar (elle ya da GitHub Actions'tan SSH ile). Veritabanı migrasyonları açılışta çalışır.
set -eu
cd "$(dirname "$0")/../.."
git pull --ff-only
cd deploy/oracle
docker compose up -d --build
docker image prune -f >/dev/null
docker compose ps
