
@echo off
setlocal
title Synchronisation FABRIQUE-ARJUPILEDA

REM Se placer a la racine du depot
cd /d "%~dp0"

echo ==========================================
echo   SYNCHRONISATION FABRIQUE - GITHUB
echo ==========================================
echo.

REM Verifier que Git est disponible
where git >nul 2>&1
if errorlevel 1 (
    echo ERREUR : Git est introuvable.
    goto erreur
)

REM Verifier le depot
git rev-parse --is-inside-work-tree >nul 2>&1
if errorlevel 1 (
    echo ERREUR : ce script doit etre a la racine du depot.
    goto erreur
)

REM Verifier la branche
for /f "delims=" %%B in ('git branch --show-current') do set BRANCHE=%%B

if not "%BRANCHE%"=="main" (
    echo ERREUR : branche actuelle "%BRANCHE%" au lieu de main.
    goto erreur
)

REM Recuperer les modifications distantes
echo.
echo Etape 1 - Recuperation depuis GitHub...
git pull --rebase
if errorlevel 1 (
    echo.
    echo ERREUR pendant la recuperation.
    echo Verifier les eventuels conflits Git.
    goto erreur
)

REM Ajouter les modifications locales
echo.
echo Etape 2 - Preparation des fichiers...
git add -A
if errorlevel 1 goto erreur

REM Verifier s'il existe des modifications
git diff --cached --quiet
if not errorlevel 1 (
    echo.
    echo Aucun changement local a enregistrer.
    goto push
)

REM Creer le commit
echo.
echo Etape 3 - Creation du commit
set "MESSAGE=Synchronisation des projets"
set /p "MESSAGE=Message du commit (Entree pour le message par defaut) : "
if not defined MESSAGE set "MESSAGE=Synchronisation des projets"

git commit -m "%MESSAGE%"
if errorlevel 1 goto erreur

REM Envoyer vers GitHub
:push
echo.
echo Etape 4 - Envoi vers GitHub...
git push
if errorlevel 1 goto erreur

echo.
echo ==========================================
echo   SYNCHRONISATION TERMINEE
echo ==========================================
echo.
git status
pause
exit /b 0

:erreur
echo.
echo ==========================================
echo   ERREUR DE SYNCHRONISATION
echo ==========================================
echo Aucune autre operation ne sera effectuee.
echo Consulte les messages affiches ci-dessus.
echo.
pause
exit /b 1
