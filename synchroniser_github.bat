
@echo off
setlocal
title Synchronisation FABRIQUE-ARJUPILEDA

REM Se placer dans le dossier contenant ce script
cd /d "%~dp0"

echo ==========================================
echo   SYNCHRONISATION FABRIQUE - GITHUB
echo ==========================================
echo.

REM Verifier que Git est disponible
where git >nul 2>&1
if errorlevel 1 (
    echo ERREUR : Git est introuvable.
    pause
    exit /b 1
)

REM Verifier le depot
git rev-parse --is-inside-work-tree >nul 2>&1
if errorlevel 1 (
    echo ERREUR : ce script doit etre place a la racine du depot.
    pause
    exit /b 1
)




git pull


echo Etape 1 - Preparation des fichiers...
git add -A
if errorlevel 1 goto erreur

REM Verifier s'il existe des modifications
git diff --cached --quiet
if not errorlevel 1 (
    echo.
    echo Aucun changement a synchroniser.
    goto push
)

echo.
echo Etape 2 - Creation du commit
set "MESSAGE=Synchronisation des projets"
set /p "MESSAGE=Message du commit (Entree pour le message par defaut) : "
if not defined MESSAGE set "MESSAGE=Synchronisation des projets"

git commit -m "%MESSAGE%"
if errorlevel 1 goto erreur

:push
echo.
echo Etape 3 - Envoi vers GitHub...
git push
if errorlevel 1 goto erreur

echo.
echo ==========================================
echo   SYNCHRONISATION TERMINEE
echo ==========================================
git status
pause
exit /b 0

:erreur
echo.
echo ==========================================
echo   ERREUR DE SYNCHRONISATION
echo ==========================================
echo Consulte les messages affiches ci-dessus.
pause
exit /b 1
