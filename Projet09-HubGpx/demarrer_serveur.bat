
@echo off
title Serveur local - Projet HTML

echo ==========================================
echo       DEMARRAGE DU SERVEUR LOCAL
echo ==========================================

cd /d "%~dp0"

echo.
echo Repertoire du projet :
echo %CD%
echo.

echo Demarrage du serveur sur le port 8000...
echo.

start "Serveur HTML - Port 8000" cmd /k "cd /d ""%CD%"" && py -m http.server 8000"

timeout /t 2 /nobreak >nul

start "" "http://localhost:8000/gpx_uploader.html"

echo.
echo Serveur lance !
echo Adresse : http://localhost:8000/
echo.
pause
