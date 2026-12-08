# YourOwnStorageTransfer — déplacement mono-fichier

Service FastAPI séparé qui orchestre le déplacement d'un fichier entre les API Dropbox, Google Drive et OneDrive existantes.

## Règle de fonctionnement

- Un seul fichier par demande ; les demandes multi-fichiers sont refusées.
- Un seul déplacement actif par utilisateur, y compris entre plusieurs onglets ou applications. Le verrou est garanti par un index unique partiel dans Supabase.
- Le navigateur envoie uniquement le chemin du fichier, les fournisseurs et le dossier de destination.
- Le service valide le jeton Supabase de l'utilisateur et relaie ce jeton ainsi que `X-App-ID` aux API fournisseurs.
- Le contenu passe entre les services côté serveur, jamais par le navigateur ni par le PC de l'utilisateur.
- La destination est vérifiée (présence du nom et contrôle de taille lorsque le fournisseur la communique) avant toute suppression de la source.
- La source n'est supprimée qu'après vérification positive de la copie. Si une étape échoue avant cela, la source est conservée.
- Après une tentative de suppression dont le résultat ne peut pas être confirmé, l'historique signale explicitement que l'état source doit être contrôlé.
- L'historique est filtré par `user_id`.

## Progression

Les phases enregistrées sont : `checking_source`, `checking_destination`, `downloading`, `uploading`, `verifying_destination`, `destination_verified`, `deleting_source`, `completed` ou `failed`. Les octets traités et le pourcentage sont enregistrés dans Supabase. Si la taille est inconnue pendant le téléchargement, l'interface affiche une progression animée indéterminée plutôt qu'un pourcentage inventé.

## Limites de cette version

- Limite par défaut : 150 MiB par fichier, réglable par `MAX_TRANSFER_SIZE`, sans dépasser les limites des API destinataires.
- Le fichier est temporairement tamponné côté serveur (mémoire/disque temporaire) avant l'envoi à l'API destination.
- Le traitement repose toujours sur `BackgroundTasks` de FastAPI : il n'y a pas de reprise automatique après redémarrage ou interruption du processus Render. Un transfert interrompu peut conserver son verrou en état `running` ; il faudra vérifier les deux clouds et traiter l'enregistrement bloqué avant de relancer.
- Les dossiers ne sont pas déplacés ; seuls les fichiers individuels sont pris en charge.
- Les doublons à destination sont refusés ; aucun écrasement silencieux.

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

## Migration Supabase obligatoire

Exécuter le fichier `schema.sql` dans le SQL Editor du projet Supabase existant avant de déployer le nouveau code. Il ajoute les colonnes de suivi et crée le verrou atomique mono-transfert par utilisateur.

**Attention :** si la table contient déjà plusieurs transferts `queued` ou `running` pour un même utilisateur, la création de l'index unique échouera. Dans ce cas, ne supprime pas les lignes au hasard : inspecte les transferts et vérifie leur présence dans les clouds avant de les clôturer manuellement.

La table reste protégée par RLS sans policy directe pour `anon`/`authenticated` ; l'API utilise `service_role` côté serveur.

## Déploiement Render

Créer ou mettre à jour le Web Service depuis `API/YourOwnStorageTransfer` :

- Build command : `pip install -r requirements.txt`
- Start command : `uvicorn main:app --host 0.0.0.0 --port $PORT`

Ne pas modifier les trois services Render des fournisseurs. Conserver l'URL Render du service dans `TRANSFER_API_URL` en haut du script de `Projet08-CloudHub/YourOwnStorage_explorateur.html`.
