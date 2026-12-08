# YourOwnStorageTransfer — V2

Service FastAPI séparé qui orchestre les transferts entre les API Dropbox, Google Drive et OneDrive existantes.

## Principe

- Le navigateur envoie uniquement les chemins sélectionnés, les fournisseurs et le dossier de destination.
- Le service valide le jeton Supabase de l'utilisateur.
- Il appelle l'API source avec le jeton de l'utilisateur et `X-App-ID` : l'API source contrôle le droit de lecture.
- Il appelle l'API destination avec le même jeton et `X-App-ID` : l'API destination contrôle le droit d'écriture.
- Le contenu passe entre les services côté serveur, jamais par le navigateur ni par le PC de l'utilisateur.
- L'historique est filtré par `user_id`. Aucun endpoint administrateur ne permet de consulter les fichiers ou transferts d'un autre utilisateur.

## Limites de cette première V2

- Limite par défaut : 150 MiB par fichier, alignée sur les limites d'upload V1 des connecteurs. Réglable par `MAX_TRANSFER_SIZE`, sans dépasser les limites des API destinataires.
- Le fichier est temporairement tamponné côté serveur (mémoire/disque temporaire) avant l'envoi multipart en flux à l'API destination.
- Le transfert est asynchrone du point de vue du navigateur ; CloudHub interroge automatiquement l'historique toutes les 3 secondes tant qu'un transfert est actif.
- La progression distingue les phases, comptabilise les octets traités et vérifie la présence du fichier dans le dossier cible avant le statut « Terminé ». Il n'y a pas encore de reprise après interruption ni d'upload résumable multi-gigaoctets.
- Le nom de fichier est conservé. La destination est le dossier choisi + ce nom.
- Avant l'envoi, le service vérifie que le dossier de destination existe et refuse le transfert si un fichier du même nom est déjà présent : aucun écrasement silencieux n'est effectué.
- Les dossiers ne sont pas transférés dans cette première itération : la sélection porte sur les fichiers.

## Installation locale

```bash
cd API/YourOwnStorageTransfer
python -m venv .venv
# Windows : .venv\\Scripts\\activate
# Linux/macOS : source .venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --reload --host 127.0.0.1 --port 8001
```

## Variables d'environnement

- `SUPABASE_URL`
- `SUPABASE_SERVICE_ROLE_KEY` — secret serveur uniquement, jamais dans le HTML.
- `DROPBOX_API_URL` (défaut : `https://yourowndropbox.onrender.com`)
- `GOOGLE_API_URL` (défaut : `https://yourowngoogledrive.onrender.com`)
- `ONEDRIVE_API_URL` (défaut : `https://yourownonedrive.onrender.com`)
- `CORS_ORIGINS` — origines exactes autorisées, dont l'URL de CloudHub en production.
- `MAX_TRANSFER_SIZE` (défaut : 157286400)
- `MAX_FILES_PER_BATCH` (défaut : 20)

## Supabase

Exécuter la version mise à jour de `schema.sql` dans le SQL Editor (elle ajoute aussi les colonnes `stage` et `bytes_transferred` aux installations déjà créées) du projet Supabase déjà utilisé par YourOwnStorage. La table est protégée par RLS et n'expose aucune policy directe aux clients ; le service l'utilise avec `service_role` côté serveur.

## Déploiement Render

Créer un nouveau Web Service depuis le dossier `API/YourOwnStorageTransfer` avec :

- Build command : `pip install -r requirements.txt`
- Start command : `uvicorn main:app --host 0.0.0.0 --port $PORT`

Ajouter les variables ci-dessus. Ne pas modifier les trois services Render existants. Une fois l'URL Render créée, renseigner cette URL dans `TRANSFER_API_URL` en haut du script de `Projet08-CloudHub/YourOwnStorage_explorateur.html`.

## Contrôle d'accès

Les autorisations effectives de lecture et d'écriture ne sont pas déduites d'un rôle administrateur : elles sont vérifiées par les API fournisseurs existantes pour chaque fichier. Si le droit de lecture source ou le droit d'écriture destination est refusé, le transfert échoue et son erreur est enregistrée pour l'utilisateur concerné.
