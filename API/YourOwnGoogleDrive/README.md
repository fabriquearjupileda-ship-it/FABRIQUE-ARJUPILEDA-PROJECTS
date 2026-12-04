# YourOwnGoogleDrive

Service mutualisé de stockage Google Drive pour les applications de la FABRIQUE-ARJUPILEDA-PROJECTS.

**Chaque utilisateur connecte son propre compte Google.** Les fichiers restent dans le Drive de cet utilisateur. Le service ne stocke pas les fichiers sur le compte Google du propriétaire de l'API.

## Arborescence

```text
API/YourOwnGoogleDrive/
  main.py
  config.py
  database.py
  security.py
  google_drive_service.py
  requirements.txt
  .env.example
  schema.sql
  README.md
```

## Architecture et cloisonnement

- Supabase Auth identifie l'utilisateur (JWT Supabase).
- Supabase conserve la connexion Google dans `google_drive_credentials` (même structure que `dropbox_credentials`) et les autorisations applicatives dans deux tables de configuration dédiées.
- Render héberge FastAPI et détient la clé Supabase Service Role, le secret OAuth Google et la clé de chiffrement.
- Google OAuth relie le compte Google personnel de chaque utilisateur.
- Le scope Drive demandé est `drive.file` : le service gère les fichiers qu'il crée/ouvre avec l'application, et non l'intégralité du Drive personnel.
- Dans le Drive de chaque utilisateur, le service crée `MyData/<app_id>/`. Chaque application dispose de son propre sous-dossier.
- Les applications clientes envoient le JWT Supabase de l'utilisateur et l'en-tête `X-App-ID`. Le serveur contrôle l'application enregistrée et le consentement de cet utilisateur avant chaque opération. L'état OAuth est signé et expire après 10 minutes ; il n'exige pas de table supplémentaire.

Les identifiants d'application présents dans une page web ne sont pas des secrets. Le contrôle d'accès protège les données par utilisateur et par autorisation. **Limite à connaître pour cette V1 :** `X-App-ID` et le contrôle de l'en-tête `Origin` identifient le contexte applicatif côté navigateur, mais ne constituent pas une preuve cryptographique qu'un logiciel client est digne de confiance (un appel HTTP hors navigateur peut falsifier `Origin`). Pour une isolation forte entre applications clientes non fiables, il faudra faire transiter les opérations par le backend propre à chaque application ou mettre en place une délivrance de capacités applicatives côté serveur. Ne pas considérer le seul `X-App-ID` comme un secret.

## 1. Supabase

1. Ouvrir le projet Supabase utilisé par la FABRIQUE.
2. Aller dans **SQL Editor**.
3. La table `google_drive_credentials` a déjà été créée. Exécuter ensuite le contenu du nouveau `schema.sql` pour créer uniquement le catalogue des applications et les autorisations applicatives.
4. Vérifier les tables `google_drive_credentials`, `google_drive_applications` et `google_drive_application_permissions`.
5. Dans **Authentication > Providers**, activer Email (ou le fournisseur d'identité retenu).

La table `google_drive_credentials` reprend les six colonnes de `dropbox_credentials` (`id`, `refresh_token_encrypted`, `account_id`, `email`, `display_name`, `updated_at`). Les deux autres tables servent uniquement au catalogue des applications et aux autorisations individuelles ; elles ne stockent aucun jeton Google. Aucune table Dropbox n'est modifiée. Les pages HTML utilisent uniquement la clé `anon`/publishable. La clé `service_role` reste exclusivement dans Render.

## 2. Google Cloud

1. Créer ou sélectionner un projet Google Cloud dédié à YourOwnGoogleDrive.
2. Activer **Google Drive API**.
3. Configurer l'écran de consentement OAuth (nom du service, adresse de support, domaines et politique de confidentialité lorsque nécessaire).
4. Créer un identifiant OAuth de type **Application Web**.
5. Ajouter l'URI de redirection exacte :
   `https://VOTRE-SERVICE.onrender.com/api/google/oauth/callback`
6. Copier le Client ID et le Client Secret dans les variables Render.

Le code demande `drive.file` ainsi que `openid`, `email` et `profile`. Le mode `offline` permet au backend de renouveler l'accès sans présence permanente de l'utilisateur.

**Attention pendant les essais :** pour une application OAuth de type External laissée en statut **Testing**, Google limite les testeurs aux comptes ajoutés dans la liste des testeurs (jusqu'à 100) et les autorisations/jetons d'actualisation expirent après 7 jours lorsque l'application demande un scope Drive comme `drive.file`. Il faudra donc refaire le consentement pendant cette phase. Pour une ouverture à des utilisateurs quelconques et une connexion durable, prévoir la publication en production et accomplir les vérifications Google requises. Voir la documentation Google sur l'expiration des jetons et les états de publication.

## 3. Générer les secrets

Depuis un terminal PowerShell dans `API/YourOwnGoogleDrive` :

```powershell
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

La première valeur devient `GOOGLE_FERNET_KEY`, la seconde `OAUTH_STATE_SECRET`. Conserver ces valeurs : perdre la clé Fernet rendrait les jetons déjà chiffrés illisibles.

## 4. Déploiement Render

Créer un **Web Service** relié au dépôt GitHub.

- Root Directory : `API/YourOwnGoogleDrive`
- Build Command : `pip install -r requirements.txt`
- Start Command : `uvicorn main:app --host 0.0.0.0 --port $PORT`

Variables d'environnement Render :

| Variable | Valeur |
|---|---|
| `SUPABASE_URL` | URL du projet Supabase |
| `SUPABASE_SERVICE_ROLE_KEY` | clé Service Role Supabase |
| `GOOGLE_CLIENT_ID` | Client ID Google |
| `GOOGLE_CLIENT_SECRET` | Client Secret Google |
| `GOOGLE_REDIRECT_URI` | URL callback Render exacte |
| `OAUTH_STATE_SECRET` | secret aléatoire généré |
| `GOOGLE_FERNET_KEY` | clé Fernet générée |
| `FRONTEND_SETTINGS_URL` | URL de `googledrive_parametrage.html` |
| `FRONTEND_TEST_URL` | URL de `googledrive_test.html` |
| `CORS_ORIGINS` | origines CloudHub séparées par virgules |

Ne jamais committer `.env` ni transmettre les secrets dans les pages HTML.

## 5. Pages CloudHub

Copier les deux pages fournies dans `Projet08-CloudHub/`.
Dans chacune, remplacer les constantes `API_BASE_URL`, `SUPABASE_URL` et `SUPABASE_ANON_KEY` par les valeurs de ton environnement. La clé Supabase anon/publishable est destinée au navigateur ; jamais la Service Role.

Lancer le serveur HTML local habituel, puis ouvrir :

- `googledrive_parametrage.html` : créer/se connecter à l'identité Supabase, autoriser CloudHub, connecter le compte Google.
- `googledrive_test.html` : statut, liste, création de dossier, dépôt, téléchargement et suppression d'un fichier de test.

## 6. Endpoints

| Méthode | Route | Fonction |
|---|---|---|
| GET | `/api/health` | Santé du service |
| GET | `/api/applications` | Applications enregistrées |
| POST | `/api/applications/authorize` | Consentement utilisateur pour une application |
| POST | `/api/applications/revoke` | Révocation d'une application |
| GET | `/api/google/connect?app_id=...` | Préparer la redirection OAuth Google |
| GET | `/api/google/oauth/callback` | Retour OAuth Google |
| POST | `/api/google/disconnect` | Déconnecter le compte Google |
| GET | `/api/storage/status` | État du compte et dossier applicatif |
| GET | `/api/storage/files?path=...` | Lister les fichiers |
| POST | `/api/storage/folder` | Créer un dossier |
| POST | `/api/storage/upload?path=...` | Déposer/remplacer un fichier |
| GET | `/api/storage/download?path=...` | Télécharger un fichier |
| DELETE | `/api/storage/file?path=...` | Supprimer un fichier |

Les routes de stockage requièrent `Authorization: Bearer <JWT Supabase>` et `X-App-ID: <app_id>`.

## 7. Ajouter une application cliente

1. Insérer une ligne dans `google_drive_applications` avec un `app_id` stable, un nom et les origines web autorisées.
2. Faire présenter le consentement à l'utilisateur dans le portail de paramétrage.
3. L'application transmet le JWT Supabase de l'utilisateur et son `X-App-ID` à l'API.
4. L'API vérifie à chaque opération le consentement et les droits lecture/écriture.

Exemple d'identifiants : `hub-gpx`, `carnet-voyages`, `favoris`.

## Limites de cette première version

- Le portail et les tests utilisent Supabase Auth Email ; les fournisseurs supplémentaires pourront être activés ensuite.
- Les opérations de stockage sont limitées aux fichiers créés/gérés par cette application via `drive.file`.
- Le code ne partage pas un compte Google de service entre utilisateurs.
- Prévoir une politique de confidentialité, des conditions d'utilisation, la suppression des données et la procédure de vérification OAuth avant diffusion publique.
- Cette première livraison doit être testée avec deux comptes Google distincts avant d'être utilisée par les applications de production.
