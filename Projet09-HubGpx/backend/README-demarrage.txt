# HUB GPX - Backend Dropbox (première version)

## 1. Installation (dans le dossier backend)

```powershell
py -m pip install -r requirements.txt
```

## 2. Démarrage

```powershell
py -m uvicorn main:app --reload --host 127.0.0.1 --port 8001
```

Laisser cette fenêtre ouverte.

## 3. Vérification

Ouvrir dans le navigateur :
- http://localhost:8001/health
- http://localhost:8001/docs

Le premier doit afficher `{"status":"ok"}`.

## 4. Configuration Dropbox

Dans la console développeur Dropbox :
- ajouter comme Redirect URI exacte :
  `http://localhost:8001/api/dropbox/callback`
- activer les permissions `files.content.write` et `account_info.read`
- copier l'App key dans la page de paramétrage HUB GPX.

Frontend attendu sur `http://localhost:8000`.

## Fichiers sensibles

Au premier lancement, le backend crée :
- `hub_gpx.sqlite3` : paramètres et jetons chiffrés ;
- `storage.key` : clé de chiffrement des jetons.

Ne pas supprimer, partager ou publier `storage.key`. Pour sauvegarder une connexion, sauvegarder ensemble la base et sa clé. Ne jamais envoyer ces fichiers dans un dépôt public.

## Limites de cette version

Cette version gère la connexion, le statut, le renouvellement et la déconnexion Dropbox.
Elle ne réalise pas encore les transferts de fichiers. Ceux-ci seront ajoutés ensuite dans le backend, puis la page `dropbox_uploader.html` sera adaptée pour appeler l'API.
