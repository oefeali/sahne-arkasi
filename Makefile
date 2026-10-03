.PHONY: help setup run migrate demo test lint check docker-up docker-down

PY ?= python3
VENV := .venv
BIN := $(VENV)/bin

help:  ## Bu yardım metni
	@grep -E '^[a-z-]+:.*##' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*## "}; {printf "  %-12s %s\n", $$1, $$2}'

setup:  ## Sanal ortam + geliştirme bağımlılıkları
	$(PY) -m venv $(VENV)
	$(BIN)/pip install -r requirements-dev.txt

migrate:  ## Veritabanı geçişlerini uygula
	$(BIN)/python manage.py migrate

demo:  ## Demo verisini yükle (yalnızca DEBUG açıkken)
	$(BIN)/python manage.py demo_veri --parola sahne-demo-2026 --yonetici

run: migrate  ## Geliştirme sunucusunu başlat
	$(BIN)/python manage.py runserver

test:  ## Testleri çalıştır (kapsama raporuyla)
	$(BIN)/pytest

lint:  ## Ruff ile kod denetimi
	$(BIN)/ruff check .

check:  ## Django sistem denetimleri + geçiş tutarlılığı
	$(BIN)/python manage.py check
	$(BIN)/python manage.py makemigrations --check --dry-run

docker-up:  ## PostgreSQL ile birlikte Docker'da çalıştır
	docker compose up --build

docker-down:  ## Docker ortamını durdur
	docker compose down
