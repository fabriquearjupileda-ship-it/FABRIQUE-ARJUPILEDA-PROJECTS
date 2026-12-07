# YourOwnDropbox

Service de stockage Dropbox personnel pour les applications de la FABRIQUE-ARJUPILEDA-PROJECTS.

Chaque utilisateur s'authentifie avec son identité Supabase et connecte son propre compte Dropbox par OAuth. Les fichiers restent dans son espace Dropbox, sous `MyData/<app_id>/`. Le backend ne stocke que les jetons de renouvellement chiffrés et les métadonnées de connexion.

## Arborescence

```text
API/YourOwnDropbox/
  main.py
  config.py
  database.py
  security.py
  dropbox_service.py
  requirements.txt
  .env.example
  schema.sql
  README.md
```

## 1. Supabase

Le code réutilise la table `dropbox_credentials` historique, dont la structure attendue est :

- `id` : identifiant UUID de l'utilisateur Supabase (clé primaire)
- `refresh_token_encrypted` : jeton Dropbox chiffré par Fernet
- `account_id`, `email`, `display_name`
- `updated_at`

Si cette table n'existe pas ou si ses colonnes diffèrent, il faut la créer/adapter avant le déploiement. Ne pas supprimer une table existante sans sauvegarde : elle peut contenir des connexions de l'ancien service.

Exécuter `schema.sql` dans Supabase SQL Editor. Il crée le catalogue `dropbox_applications` et les consentements `dropbox_application_permissions`. Activer Email dans Authentication > Providers (ou le fournisseur d'identité retenu). Le navigateur utilise uniquement la clé anon/publishable ; la clé Service Role reste dans Render.

## 2. Dropbox App Console

1. Créer une application Dropbox dans l'App Console.
2. Choisir l'accès **Scoped access** et le type de contenu adapté à l'usage personnel (App folder si souhaité, ou Full Dropbox si la stratégie d'accès l'exige).
3. Dans Permissions, activer `account_info.read`, `files.metadata.read`, `files.metadata.write`, `files.content.read`, `files.content.write`.
4. Ajouter exactement l'URI de redirection :
   `https://VOTRE-SERVICE.onrender.com/api/dropbox/oauth/callback`
5. Reporter App key et App secret dans Render.

**Choix de périmètre Dropbox :** le code utilise des chemins `/MyData/<app_id>/` dans l'espace accessible au jeton. Avec une application Dropbox configurée en **App folder**, ce chemin est à l'intérieur du dossier applicatif Dropbox et ne correspond pas nécessairement à la racine générale du compte. Avec **Full Dropbox**, il se trouve à la racine de l'espace Dropbox. Le choix doit être cohérent avec l'objectif de stockage ; le code n'élargit jamais les droits accordés par Dropbox.

Dropbox renvoie un refresh token lorsque `token_access_type=offline` est demandé. Le backend renouvelle un access token à la demande ; il ne stocke jamais l'access token temporaire.

## 3. Générer les secrets

Depuis PowerShell dans `API/YourOwnDropbox` :

```powershell
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

Reporter les valeurs dans `DROPBOX_FERNET_KEY` et `OAUTH_STATE_SECRET`. Conserver durablement la clé Fernet : la perdre rend les jetons chiffrés irrécupérables.

## 4. Déploiement Render

Créer un Web Service :

- Root Directory : `API/YourOwnDropbox`
- Build Command : `pip install -r requirements.txt`
- Start Command : `uvicorn main:app --host 0.0.0.0 --port $PORT`

Variables Render : `SUPABASE_URL`, `SUPABASE_SERVICE_ROLE_KEY`, `DROPBOX_APP_KEY`, `DROPBOX_APP_SECRET`, `DROPBOX_REDIRECT_URI`, `OAUTH_STATE_SECRET`, `DROPBOX_FERNET_KEY`, `FRONTEND_SETTINGS_URL`, `FRONTEND_TEST_URL`, `CORS_ORIGINS`, `MAX_UPLOAD_SIZE`.

Ne jamais committer `.env` ou exposer la clé Service Role dans le navigateur.

## 5. Endpoints

| Méthode | Route | Fonction |
|---|---|---|
| GET | `/api/health` | Santé |
| GET | `/api/applications` | Catalogue des applications |
| POST | `/api/applications/authorize` | Consentement individuel |
| POST | `/api/applications/revoke` | Révocation d'une application |
| GET | `/api/dropbox/connect?app_id=...` | Préparer OAuth Dropbox |
| GET | `/api/dropbox/oauth/callback` | Retour OAuth |
| POST | `/api/dropbox/disconnect` | Supprimer la connexion locale, sans toucher aux fichiers |
| GET | `/api/storage/status` | État du compte et dossier applicatif |
| GET | `/api/storage/files?path=...` | Lister les fichiers |
| POST | `/api/storage/folder` | Créer un dossier |
| POST | `/api/storage/upload?path=...` | Déposer/remplacer un fichier |
| GET | `/api/storage/download?path=...` | Télécharger un fichier |
| DELETE | `/api/storage/file?path=...` | Supprimer un fichier |

Les routes de stockage requièrent `Authorization: Bearer <JWT Supabase>` et `X-App-ID: <app_id>`. Les chemins sont relatifs au dossier applicatif `MyData/<app_id>`.

## 6. Applications clientes

Insérer chaque application dans `dropbox_applications`, avec un `app_id` stable et ses origines web autorisées. L'utilisateur doit autoriser l'application avant de lancer OAuth. Chaque requête de stockage vérifie le JWT Supabase, l'application active, l'origine lorsqu'elle est présente, le consentement individuel et le droit lecture/écriture.

`X-App-ID` et `Origin` ne sont pas des secrets ni une preuve cryptographique de confiance du logiciel client. Pour des clients non fiables, faire transiter les opérations par leur propre backend ou mettre en place des capacités applicatives côté serveur.

## 7. Sécurité et limites V1

- Les jetons de renouvellement sont chiffrés avec Fernet dans Supabase.
- L'état OAuth est signé et expire après 10 minutes.
- La révocation d'une application ne supprime pas les fichiers.
- La déconnexion supprime uniquement la ligne locale de connexion ; les fichiers Dropbox restent intacts. Pour révoquer également l'autorisation chez Dropbox, utiliser la gestion des applications connectées dans le compte Dropbox ou ajouter ultérieurement un appel explicite de révocation.
- L'upload V1 lit le fichier en mémoire et est limité par `MAX_UPLOAD_SIZE` (150 MiB par défaut). Pour de gros fichiers, implémenter l'upload en session/chunks.
- Tester avec deux comptes Supabase et deux comptes Dropbox distincts avant mise en production.
