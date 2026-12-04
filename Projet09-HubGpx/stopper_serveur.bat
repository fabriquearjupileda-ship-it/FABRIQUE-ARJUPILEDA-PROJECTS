
@echo off
title Arret du serveur local

echo ==========================================
echo         ARRET DU SERVEUR LOCAL
echo ==========================================

echo.
echo Recherche du processus utilisant le port 8000...

for /f "tokens=5" %%a in ('netstat -ano ^| findstr LISTENING ^| findstr ":8000 "') do (
    echo Arret du processus %%a
    taskkill /PID %%a /F >nul 2>&1
)

echo.
echo Serveur local arrete.
echo.
pause
