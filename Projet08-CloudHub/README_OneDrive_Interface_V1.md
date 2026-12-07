# YourOwnStorage — Interface OneDrive V1

## Fichiers ajoutés / modifiés
- `Projet08-CloudHub/YourOwnStorage_explorateur.html` : ajout du lien Paramétrage / Diagnostic OneDrive dans le panneau Microsoft OneDrive.
- `Projet08-CloudHub/onedrive_parametrage.html` : page de connexion, autorisation CloudHub, état du stockage et désassociation.

## Utilisation locale
Depuis la racine du dépôt :
```bash
python -m http.server 8000
```
Puis ouvrir :
`http://localhost:8000/Projet08-CloudHub/YourOwnStorage_explorateur.html`

Page de diagnostic :
`http://localhost:8000/Projet08-CloudHub/onedrive_parametrage.html`

## Backend
API : `https://yourownonedrive.onrender.com`
Callback Microsoft attendu : `https://yourownonedrive.onrender.com/api/onedrive/oauth/callback`
Application CloudHub : `cloudhub-test`
Dossier logique : `MyData/cloudhub-test`

## Sécurité
Aucun secret Microsoft, clé de chiffrement, ni clé Supabase service role ne doit être placé dans les fichiers HTML. Les secrets restent dans les variables d'environnement Render. La page utilise uniquement la clé publique Supabase déjà utilisée par les pages existantes.

## Limites / vérifications restantes
Cette livraison raccorde l'interface au backend déployé. La présence des routes Swagger ne prouve pas encore toutes les opérations réelles. Il reste à tester avec un compte Microsoft personnel : connexion OAuth, statut, listing, création de dossier, upload, download, suppression et désassociation. La désassociation doit préserver les fichiers distants.
