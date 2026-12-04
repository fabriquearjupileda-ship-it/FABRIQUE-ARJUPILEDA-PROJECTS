# HUB GPX - Publication Git
# A lancer depuis le terminal PowerShell de Visual Studio Code.
# Le script ne stocke aucun identifiant ni mot de passe.

$ErrorActionPreference = "Stop"

function Stop-Script([string]$Message) {
    Write-Host ""
    Write-Host $Message -ForegroundColor Red
    Write-Host ""
    Read-Host "Appuie sur Entree pour fermer"
    exit 1
}

Write-Host ""
Write-Host "==============================================" -ForegroundColor Cyan
Write-Host "       HUB GPX - Publication vers Git" -ForegroundColor Cyan
Write-Host "==============================================" -ForegroundColor Cyan
Write-Host ""

# Verifier la presence de Git
if (-not (Get-Command git -ErrorAction SilentlyContinue)) {
    Stop-Script "Git n'est pas installe ou n'est pas accessible dans le PATH."
}

# Se placer dans le depot Git (depuis le dossier courant ou un sous-dossier)
$repoRoot = git rev-parse --show-toplevel 2>$null
if ($LASTEXITCODE -ne 0 -or -not $repoRoot) {
    Stop-Script "Ce dossier n'appartient pas a un depot Git. Ouvre le dossier racine de HUB GPX dans VSC."
}
Set-Location $repoRoot

Write-Host "Depot : $repoRoot" -ForegroundColor Green

# Verifier la branche
$branch = git branch --show-current
if (-not $branch) {
    Stop-Script "Impossible de determiner la branche courante (HEAD detache)."
}
Write-Host "Branche : $branch"

# Verifier le depot distant
$remoteUrl = git remote get-url origin 2>$null
if ($LASTEXITCODE -ne 0 -or -not $remoteUrl) {
    Stop-Script "Aucun depot distant 'origin' n'est configure. Configure d'abord le depot GitHub."
}
Write-Host "Depot distant : $remoteUrl"

# Afficher l'etat initial
Write-Host ""
Write-Host "--- Fichiers modifies / ajoutes / supprimes ---" -ForegroundColor Yellow
git status --short

if ($LASTEXITCODE -ne 0) {
    Stop-Script "Impossible de lire l'etat Git."
}

$confirmStage = Read-Host "Veux-tu preparer TOUS les changements de ce depot (git add -A) ? [o/N]"
if ($confirmStage -notin @("o", "O", "oui", "OUI")) {
    Write-Host "Publication annulee. Aucun changement n'a ete publie." -ForegroundColor Yellow
    exit 0
}

git add -A
if ($LASTEXITCODE -ne 0) {
    Stop-Script "Echec de git add."
}

Write-Host ""
Write-Host "--- Contenu qui sera inclus dans le commit ---" -ForegroundColor Yellow
git diff --cached --name-status
git diff --cached --stat

if ($LASTEXITCODE -ne 0) {
    Stop-Script "Impossible d'examiner les changements prepares."
}

Write-Host ""
Write-Host "IMPORTANT : verifie qu'aucun secret, mot de passe, jeton, fichier .env ou fichier prive n'est inclus."
$confirmCommit = Read-Host "Confirmer la creation du commit ? [o/N]"
if ($confirmCommit -notin @("o", "O", "oui", "OUI")) {
    Write-Host "Commit annule. Les fichiers restent prepares (staged) dans Git, mais rien n'a ete envoye." -ForegroundColor Yellow
    exit 0
}

$commitMessage = Read-Host "Message du commit (ex. Mise a jour de l'import GPX)"
if ([string]::IsNullOrWhiteSpace($commitMessage)) {
    Stop-Script "Le message du commit ne peut pas etre vide. Les fichiers restent prepares."
}

git commit -m $commitMessage
if ($LASTEXITCODE -ne 0) {
    Stop-Script "Le commit a echoue. Verifie la configuration Git et les messages ci-dessus."
}

Write-Host ""
Write-Host "--- Envoi vers GitHub ---" -ForegroundColor Yellow

# Si la branche suit deja une branche distante, push normal.
# Sinon, creation du suivi distant avec -u.
$upstream = git rev-parse --abbrev-ref --symbolic-full-name '@{u}' 2>$null
if ($LASTEXITCODE -eq 0 -and $upstream) {
    git push
} else {
    git push -u origin $branch
}

if ($LASTEXITCODE -ne 0) {
    Write-Host ""
    Write-Host "Le commit local a ete cree, mais le push a echoue." -ForegroundColor Red
    Write-Host "Verifie ta connexion/authentification GitHub, puis relance le script."
    Read-Host "Appuie sur Entree pour fermer"
    exit 1
}

Write-Host ""
Write-Host "Publication terminee avec succes !" -ForegroundColor Green
Write-Host "Branche : $branch"
Write-Host "Commit : $commitMessage"
Write-Host ""
Read-Host "Appuie sur Entree pour fermer"
