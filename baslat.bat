@echo off
setlocal
chcp 65001 >nul
title SAHNE ARKASI
cd /d "%~dp0"

echo ==================================================
echo            S A H N E   A R K A S I
echo        Tiyatro Prova ^& Senaryo Yonetimi
echo ==================================================
echo.

REM --- Python bul (py launcher veya python) ---
set "PYCMD="
where py >nul 2>nul && set "PYCMD=py -3"
if not defined PYCMD (
    where python >nul 2>nul && set "PYCMD=python"
)
if not defined PYCMD (
    echo HATA: Python 3.12 veya uzeri bulunamadi.
    echo       https://www.python.org/downloads/ adresinden kurun ve tekrar deneyin.
    pause
    exit /b 1
)

REM --- Ilk kurulum mu? (veritabani henuz yoksa demo verisi yuklenecek) ---
set "ILK_KURULUM=0"
if not exist "db.sqlite3" set "ILK_KURULUM=1"

REM --- 1) Sanal ortam (.venv) ---
if not exist ".venv\Scripts\python.exe" (
    echo [1/4] Sanal ortam olusturuluyor...
    %PYCMD% -m venv .venv
    if errorlevel 1 (
        echo HATA: Sanal ortam olusturulamadi.
        pause
        exit /b 1
    )
)
set "PY=.venv\Scripts\python.exe"

REM --- 2) Bagimliliklar ---
echo [2/4] Bagimliliklar kuruluyor...
"%PY%" -m pip install -q --disable-pip-version-check -r requirements.txt
if errorlevel 1 (
    echo HATA: Bagimliliklar kurulamadi. Internet baglantinizi kontrol edin.
    pause
    exit /b 1
)

REM --- 3) Veritabani ---
echo [3/4] Veritabani hazirlaniyor...
"%PY%" manage.py migrate --noinput
if errorlevel 1 (
    echo HATA: Veritabani hazirlanamadi.
    pause
    exit /b 1
)
if "%ILK_KURULUM%"=="1" (
    echo      Ilk calistirma: demo verisi yukleniyor...
    "%PY%" manage.py demo_veri --parola sahne-demo-2026 --yonetici
    echo.
    echo      Demo giris: deniz ^(yonetmen^) / aylin ^(oyuncu^) / tuna ^(teknik^)
    echo      Parola    : sahne-demo-2026   ^(yalnizca yerel gelistirme icin^)
)

REM --- 4) Sunucu ---
echo [4/4] Sunucu baslatiliyor:  http://127.0.0.1:8000/
echo      ^(Durdurmak icin bu pencerede CTRL + C^)
echo.
start "" http://127.0.0.1:8000/
"%PY%" manage.py runserver

pause
