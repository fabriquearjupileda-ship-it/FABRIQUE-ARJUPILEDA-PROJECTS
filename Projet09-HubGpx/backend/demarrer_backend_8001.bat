@echo off
setlocal
title HUB GPX - Backend local (port 8001)

REM Se placer dans le dossier contenant ce fichier BAT et main.py.
cd /d "%~dp0"

echo.
echo ==========================================
echo       HUB GPX - DEMARRAGE BACKEND
echo ==========================================
echo Dossier : %CD%
echo.

if not exist "main.py" (
    echo ERREUR : main.py est introuvable dans ce dossier.
    echo Place ce fichier BAT a cote de main.py.
    echo.
    pause
    exit /b 1
)

where py >nul 2>&1
if errorlevel 1 (
    echo ERREUR : le lanceur Python "py" est introuvable.
    echo Installe Python ou adapte ce script a ton installation.
    echo.
    pause
    exit /b 1
)

REM Verifier si le port 8001 est deja utilise.
powershell -NoProfile -ExecutionPolicy Bypass -Command "$c=Get-NetTCPConnection -LocalPort 8001 -State Listen -ErrorAction SilentlyContinue; if ($c) { exit 0 } else { exit 1 }"
if not errorlevel 1 (
    echo Le port 8001 est deja utilise.
    echo Pour relancer le backend, utilise redemarrer_backend_8001.bat.
    echo.
    pause
    exit /b 2
)

REM Installer les dependances uniquement si les imports necessaires echouent.
py -c "import fastapi, uvicorn, httpx, cryptography" >nul 2>&1
if errorlevel 1 (
    if not exist "requirements.txt" (
        echo ERREUR : dependances Python manquantes et requirements.txt introuvable.
        echo.
        pause
        exit /b 1
    )
    echo Installation des dependances du backend...
    py -m pip install -r requirements.txt
    if errorlevel 1 (
        echo ERREUR pendant l'installation des dependances.
        echo.
        pause
        exit /b 1
    )
)

echo.
echo Backend HUB GPX : http://localhost:8001
echo Documentation API : http://localhost:8001/docs
echo Arret : CTRL+C
echo.

py -m uvicorn main:app --reload --host 127.0.0.1 --port 8001

echo.
echo Le processus backend est termine.
pause
