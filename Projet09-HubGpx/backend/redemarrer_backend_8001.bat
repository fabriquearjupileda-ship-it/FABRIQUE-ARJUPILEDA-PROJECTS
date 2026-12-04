@echo off
setlocal
title HUB GPX - Redemarrage backend (port 8001)

cd /d "%~dp0"

echo.
echo ==========================================
echo       HUB GPX - REDEMARRAGE BACKEND
echo ==========================================
echo.

if not exist "main.py" (
    echo ERREUR : main.py est introuvable dans ce dossier.
    echo Place ce fichier BAT a cote de main.py.
    echo.
    pause
    exit /b 1
)

echo Recherche du processus qui ecoute sur le port 8001...
powershell -NoProfile -ExecutionPolicy Bypass -Command ^
  "$c=Get-NetTCPConnection -LocalPort 8001 -State Listen -ErrorAction SilentlyContinue; if ($c) { $ids=$c | Select-Object -ExpandProperty OwningProcess -Unique; foreach ($id in $ids) { try { Stop-Process -Id $id -Force -ErrorAction Stop; Write-Output ('Processus arrete : PID ' + $id) } catch { Write-Output ('Impossible d''arreter le PID ' + $id + ' : ' + $_.Exception.Message) } } } else { Write-Output 'Aucun processus actif sur le port 8001.' }"

if errorlevel 1 (
    echo Attention : la detection ou l'arret du processus a rencontre un probleme.
    echo.
)

timeout /t 2 /nobreak >nul

echo.
echo Relancement du backend...
echo.

call "%~dp0demarrer_backend_8001.bat"
