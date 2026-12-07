# YourOwnOneDrive — V1

Connecteur Microsoft OneDrive de YourOwnStorage, construit sur le modèle des API Dropbox et Google Drive du projet.

## Périmètre
- OAuth Microsoft identity platform v2, comptes Microsoft personnels et professionnels/scolaires (`common`).
- Permissions Graph déléguées : `User.Read`, `Files.ReadWrite`, `offline_access` et scopes OpenID.
- Refresh token chiffré avec Fernet dans Supabase ; access token conservé temporairement en mémoire côté service.
- Dossier logique `MyData/<app_id>/`, par exemple `MyData/cloudhub-test`.
- Statut, liste, création de sous-dossiers, upload, download, suppression.
- Désassociation sans suppression des fichiers distants.

**Portée du consentement :** `Files.ReadWrite` autorise l'application à lire, créer, modifier et supprimer les fichiers du compte de l'utilisateur connecté. C'est plus large que le seul dossier MyData. Les routes de ce connecteur restreignent néanmoins les opérations de stockage à `MyData/<app_id>` et empêchent de remonter au-dessus de ce dossier. Le consentement Microsoft n'est pas limité à ce dossier.

## 1. Inscription Microsoft Entra
1. Ouvrir https://entra.microsoft.com/ puis App registrations > New registration.
2. Nom : `YourOwnOneDrive`.
3. Types de comptes : **Accounts in any organizational directory and personal Microsoft accounts**.
4. Ajouter une URI de redirection plateforme Web :
   `https://yourownedrive.onrender.com/api/onedrive/oauth/callback`
5. Dans API permissions > Microsoft Graph > Delegated permissions, ajouter `User.Read` et `Files.ReadWrite`.
6. Dans Certificates & secrets, créer un client secret et copier sa valeur immédiatement.
7. Conserver l'Application (client) ID et le secret dans Render seulement.

Références :
- https://learn.microsoft.com/entra/identity-platform/v2-oauth2-auth-code-flow
- https://learn.microsoft.com/graph/permissions-reference
- https://learn.microsoft.com/graph/api/driveitem-list-children

## 2. Secrets du connecteur
Dans PowerShell depuis ce dossier :
```powershell
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
python -c "import secrets; print(secrets.token_urlsafe(48))"
```
Créer des valeurs neuves et distinctes pour `ONEDRIVE_FERNET_KEY` et `OAUTH_STATE_SECRET`. Ne pas réutiliser les clés Dropbox/Google. Conserver la clé Fernet durablement.

## 3. Supabase
Exécuter `schema.sql` dans le SQL Editor Supabase. Il crée :
- `onedrive_credentials`
- `onedrive_applications`
- `onedrive_application_permissions`

Le script ne modifie aucune table Dropbox ou Google. Il enregistre `cloudhub-test` et les origines localhost.

## 4. Render
Créer un Web Service :
- Name : `yourownedrive`
- Root Directory : `API/YourOwnOneDrive`
- Build : `pip install -r requirements.txt`
- Start : `uvicorn main:app --host 0.0.0.0 --port $PORT`

Variables à configurer : `SUPABASE_URL`, `SUPABASE_SERVICE_ROLE_KEY`, `ONEDRIVE_CLIENT_ID`, `ONEDRIVE_CLIENT_SECRET`, `ONEDRIVE_REDIRECT_URI`, `MICROSOFT_TENANT=common`, `OAUTH_STATE_SECRET`, `ONEDRIVE_FERNET_KEY`, `FRONTEND_SETTINGS_URL`, `CORS_ORIGINS`, `MAX_UPLOAD_SIZE=157286400`.

Callback attendu :
`https://yourownedrive.onrender.com/api/onedrive/oauth/callback`

Après déploiement, vérifier `/api/health`. Si Render attribue une URL différente, ajuster la callback dans Entra et `providers.onedrive.api` dans le HTML.

## 5. Frontend et parcours
La page `Projet08-CloudHub/YourOwnStorage_explorateur.html` contient le panneau OneDrive. Elle :
1. utilise la session Supabase existante ;
2. autorise CloudHub dans le catalogue YourOwnOneDrive ;
3. lance le parcours OAuth Microsoft ;
4. revient sur l'explorateur et affiche `MyData/cloudhub-test`.

## 6. Endpoints
| Méthode | Route | Fonction |
|---|---|---|
| GET | `/api/health` | Santé |
| GET | `/api/applications` | Catalogue |
| POST | `/api/applications/authorize` | Consentement CloudHub |
| POST | `/api/applications/revoke` | Révocation CloudHub |
| GET | `/api/onedrive/connect?app_id=...` | Préparer OAuth |
| GET | `/api/onedrive/oauth/callback` | Retour OAuth |
| POST | `/api/onedrive/disconnect` | Supprimer les jetons locaux |
| GET | `/api/storage/status` | État du compte |
| GET | `/api/storage/files?path=...` | Lister |
| POST | `/api/storage/folder` | Créer dossier |
| POST | `/api/storage/upload?path=...` | Envoyer/remplacer |
| GET | `/api/storage/download?path=...` | Télécharger |
| DELETE | `/api/storage/file?path=...` | Supprimer fichier |

## 7. Limites V1
- Le scope `Files.ReadWrite` donne une portée déléguée large ; le connecteur borne ses propres opérations au dossier applicatif.
- Le connecteur utilise un utilisateur connecté, pas de permission applicative sans utilisateur.
- Upload en mémoire, limité par `MAX_UPLOAD_SIZE` (150 MiB). Les gros fichiers demanderont une session d'upload Graph.
- La désassociation supprime les identifiants locaux, sans supprimer les fichiers OneDrive.
- Tester au minimum un compte Microsoft personnel et un compte professionnel/scolaire avant production.
