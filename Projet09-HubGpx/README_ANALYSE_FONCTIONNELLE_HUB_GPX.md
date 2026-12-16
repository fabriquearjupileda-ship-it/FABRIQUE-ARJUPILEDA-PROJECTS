# HUB GPX — Analyse fonctionnelle et cartographie du projet

**Version de l'analyse :** 16 décembre 2026  
**Sources :** archive `Projet09-HubGpx.zip` et capture d'écran du répertoire Windows communiquée ensuite.  
**Objet :** décrire les pages HTML, leurs fonctions, les relations entre elles, le backend et l'organisation actuelle du menu.

> **Précaution sur les versions :** l'archive ZIP contient les noms de fichiers antérieurs au renommage. La capture d'écran montre l'état plus récent du répertoire, avec les fichiers renommés `fonction1-...` à `fonction10-...` et deux versions de la fonction 6. Les correspondances ci-dessous associent les anciens fichiers de l'archive aux noms visibles dans la capture. L'archive ne contient pas la version mise à jour de `index.html` visible dans la capture ; l'analyse du menu tient donc compte de cette capture, et non de l'ancien menu présent dans le ZIP.

---

## 1. Synthèse générale

Le projet HUB GPX rassemble des outils destinés à manipuler, analyser, corriger, produire et à terme centraliser des traces vélo au format GPX.

Il se compose de quatre ensembles :

1. **Traitement des traces GPX dans le navigateur** : lecture/cartographie, calculs de distance et durée, contrôle statistique, fusion/simplification, renommage en lot et génération d'une trace réalisée à partir d'un parcours planifié.
2. **Import et stockage** : préparation d'un import, paramétrage Dropbox et API Python/FastAPI pour la configuration et l'authentification.
3. **CloudHub** : prototype de disque virtuel multi-cloud, encore local et non connecté aux fournisseurs.
4. **Navigation et documentation** : `index.html` comme menu du projet et le cahier des charges HUB GPX V2.

La partie la plus concrète est actuellement constituée des outils de manipulation/analyse GPX autonomes. La centralisation des fichiers et la synchronisation multi-cloud constituent plutôt le début d'une infrastructure : l'authentification Dropbox existe, mais le transfert effectif des fichiers GPX n'est pas encore implémenté dans le code examiné.

## 2. Inventaire des pages HTML

Les noms indiqués en gras sont ceux visibles dans la capture d'écran du répertoire. Les anciens noms entre parenthèses sont ceux trouvés dans l'archive ZIP.

### Fonction 1 — `fonction1-gpx-tools.html`
Ancien nom : `gpx-tools.html`

**Objet :** lecteur, éditeur et visualiseur d'une trace GPX.

Fonctions identifiées dans le code :
- ouverture et lecture d'un fichier GPX local ;
- extraction des points, coordonnées et horodatages ;
- calcul d'informations sur la trace, notamment distance et durée ;
- calcul de distances entre points (formule de Haversine) ;
- affichage de la trace sur une carte avec Leaflet ;
- inversion du sens de la trace ;
- traitement des horaires associés aux points lors de l'inversion ;
- modification de la date et de l'heure de départ ;
- possibilité de recalculer les horaires des points en conservant les intervalles ;
- réinitialisation des modifications ;
- export/téléchargement du GPX modifié.

Le traitement du fichier est réalisé dans le navigateur ; le texte de la page indique que le GPX n'est pas envoyé au serveur. Leaflet est chargé depuis un CDN.

**Rôle dans l'ensemble :** outil de consultation, visualisation cartographique et correction ponctuelle d'une trace existante.

### Fonction 2 — `fonction2-GPXduree-distance.html`
Ancien nom : `GPXduree-distance.html`

**Objet :** analyse de distance et de durée d'un GPX.

Fonctions identifiées :
- sélection d'un fichier GPX ;
- lecture et analyse du XML ;
- parcours des pistes et segments ;
- calcul des distances successives entre points avec Haversine ;
- calcul de moyennes/statistiques via la fonction `computeAverages` ;
- lancement de l'analyse par l'interface.

**Rôle :** obtenir des métriques de distance et de durée/moyennes, notamment pour des fichiers comportant plusieurs pistes ou segments.

### Fonction 3 — `fonction3-QualiteGPX.html`
Ancien nom : `QualiteGPX.html`

**Objet :** analyse statistique de la qualité d'une trace.

Fonctions identifiées :
- déclenchement de l'analyse à la sélection d'un fichier ;
- calcul de distances entre points ;
- calcul de statistiques à partir de tableaux de valeurs avec la fonction `stats(array)` ;
- présentation d'indicateurs destinés à apprécier la cohérence de la trace.

**Limite :** le code comporte des calculs statistiques, mais ne permet pas d'affirmer qu'il implémente une grille exhaustive de détection de toutes les anomalies GPX. Les critères métier doivent être validés par des essais.

**Rôle :** contrôle technique/statistique d'un GPX avant ou après traitement.

### Fonction 4 — `fonction4-GenereGPXmultiTracks.html`
Ancien nom : `GenereGPXmultiTracks.html`

**Objet :** fusion de plusieurs traces/pistes et simplification du nombre de points.

Fonctions identifiées :
- sélection de plusieurs fichiers GPX ;
- lecture et extraction des pistes/segments ;
- choix d'un ratio de simplification (conserver tous les points, un point sur deux, un sur trois ou un sur cinq) ;
- regroupement/fusion des pistes sélectionnées ;
- génération d'un nouveau contenu GPX ;
- export/téléchargement du fichier produit.

**Rôle :** assembler plusieurs traces et alléger le GPX résultant.

### Fonction 5 — `fonction5-AnalyseGPX2.html`
Ancien nom : `AnalyseGPX2.html`

**Objet :** traitement et renommage de fichiers GPX par lot.

Fonctions identifiées :
- sélection de plusieurs fichiers ;
- traitement du lot par `processFiles()` ;
- utilisation de JSZip chargé depuis un CDN ;
- génération d'une archive ZIP contenant les fichiers traités/renommés.

**Rôle :** normaliser ou organiser les noms d'un ensemble de fichiers et restituer le résultat dans une archive.

**Point à vérifier :** les règles exactes de renommage, la gestion des doublons et la conservation des extensions méritent des tests avec un lot représentatif.

### Fonction 6 — `fonction6-GPXplanifie-vers-GPXrealise1.html`
Ancien nom : `gpx_planifie_vers_realise1.html`

**Objet :** produire une trace GPX « réalisée » à partir d'un parcours planifié.

Fonctions identifiées :
- chargement d'un GPX planifié ;
- saisie d'une date et d'une heure de départ ;
- saisie d'une vitesse moyenne (valeur initiale visible dans le code : 20 km/h) ;
- calcul des distances successives entre points ;
- génération d'horodatages à partir des distances et de la vitesse moyenne ;
- création et téléchargement d'un nouveau GPX.

**Rôle :** attribuer une chronologie théorique à une géométrie de parcours en fonction d'une vitesse moyenne.

### Fonction 6 — `fonction6-GPXplanifie-vers-GPXrealise2.html`
Ancien nom : `gpx_planifie_vers_realise (3).html`

**Objet :** seconde version du convertisseur planifié vers réalisé.

La page poursuit le même objectif général :
- chargement d'un GPX planifié ;
- définition d'un départ et d'une vitesse moyenne ;
- calcul des distances entre points ;
- génération d'horodatages ;
- production d'un fichier GPX téléchargeable.

Cette variante possède un code plus développé que la version 1 dans l'archive et une gestion du chargement de fichier différente.

**Rôle :** variante alternative de la fonction 6, conservée volontairement en parallèle. Il ne faut pas la considérer comme un doublon accidentel ni supprimer l'autre version sans comparaison. Pour choisir une version de référence, il faudra les tester sur les mêmes GPX et comparer les fichiers produits, les horaires et les cas limites.

### Fonction 7 — `fonction7-GPXuploader.html`
Ancien nom : `gpx_uploader.html`

**Objet :** écran d'import et de préparation de fichiers dans HUB GPX.

Fonctions identifiées :
- interrogation de l'état du stockage via `GET /api/storage/status` ;
- saisie/nettoyage d'un chemin de destination ;
- sélection de fichiers via le sélecteur du navigateur ;
- prise en charge d'une zone de glisser-déposer ;
- affichage des fichiers sélectionnés et de leur taille ;
- possibilité de vider la sélection ;
- affichage des emplacements/états de stockage ;
- lien vers l'écran de paramétrage des stockages.

**Limite explicite :** le transfert effectif des fichiers vers le stockage n'est pas raccordé à une API d'upload dans la version examinée. L'écran prépare la sélection, mais ne réalise pas encore un véritable envoi vers Dropbox.

### Fonction 8 — `fonction8-GPXuploader-parametrage.html`
Ancien nom : `gpx_uploader_parametrage.html`

**Objet :** paramétrage des fournisseurs de stockage.

Fonctions identifiées :
- saisie et enregistrement de la Dropbox App Key ;
- consultation de l'état de configuration/connexion ;
- démarrage de l'authentification OAuth Dropbox ;
- gestion du retour OAuth (succès ou erreur) dans les paramètres de l'URL ;
- déconnexion Dropbox ;
- appels au backend par une fonction commune de type `apiRequest()`.

OneDrive et Google Drive apparaissent comme emplacements réservés, sans intégration opérationnelle identifiée dans le code.

**Lien de navigation à vérifier :** dans la version contenue dans le ZIP, le lien de retour vers l'import cible `dropbox_uploader.html`, alors que le fichier présent est `gpx_uploader.html`. Si ce lien n'a pas été corrigé depuis, il faut le remplacer par `fonction7-GPXuploader.html` (ou par le nom effectivement utilisé dans le répertoire).

### Fonction 9 — `fonction9-CahierDesCharges-HUB-GPX-V2.html`
Ancien nom : `Cahier_des_charges_HUB_GPX_V2.html`

**Objet :** document de cadrage fonctionnel et technique, et non outil de manipulation GPX.

Le document traite notamment :
- vision, objectifs et périmètre du HUB GPX ;
- distinction entre parcours prévu/planifié et trace réellement enregistrée ;
- appareils, applications et plateformes sources ;
- synchronisation et échanges ;
- stockages personnels et auto-hébergement ;
- périmètre MVP ;
- outils d'analyse et de traitement GPX ;
- interface web et architecture technique ;
- sécurité, confidentialité et réversibilité ;
- connecteurs, feuille de route, critères d'acceptation, risques et questions ouvertes ;
- liens vers des documentations externes.

**À distinguer :** les fonctionnalités décrites dans le cahier des charges sont des objectifs ou exigences. Leur présence dans ce document ne prouve pas qu'elles sont déjà développées.

### Fonction 10 — `fonction10-cloudhub-disque-virtuel.html`
Ancien nom : `cloudhub_disque_virtuel.html`

**Objet :** prototype d'un disque virtuel multi-cloud.

Fonctions identifiées :
- affichage d'une arborescence virtuelle ;
- présentation de fournisseurs/espaces et d'une vue d'ensemble des fichiers ;
- ajout, modification et retrait d'un espace dans la représentation ;
- sélection d'un espace pour afficher son contenu simulé ;
- création de dossiers dans l'arborescence virtuelle ;
- calcul d'indicateurs de capacité, d'occupation et de nombre/taille des dossiers ;
- actualisation de l'affichage ;
- export de la configuration en JSON ;
- persistance de la configuration dans `localStorage`.

**Limite importante :** le code observé constitue un prototype local. Il ne réalise pas de connexion effective aux fournisseurs cloud ni de lecture/écriture réelle de leurs fichiers. Le retrait d'un espace de la vue ne supprime pas les fichiers du service cloud.

### Page d'accueil — `index.html`

La capture d'écran du répertoire montre un fichier `index.html` à la racine. Elle montre également les fichiers renommés et les deux variantes de la fonction 6.

Le menu doit servir de point d'entrée aux fonctions suivantes :

| Entrée du menu | Fichier cible |
|---|---|
| Fonction 1 | `fonction1-gpx-tools.html` |
| Fonction 2 | `fonction2-GPXduree-distance.html` |
| Fonction 3 | `fonction3-QualiteGPX.html` |
| Fonction 4 | `fonction4-GenereGPXmultiTracks.html` |
| Fonction 5 | `fonction5-AnalyseGPX2.html` |
| Fonction 6 — version 1 | `fonction6-GPXplanifie-vers-GPXrealise1.html` |
| Fonction 6 — version 2 | `fonction6-GPXplanifie-vers-GPXrealise2.html` |
| Fonction 7 | `fonction7-GPXuploader.html` |
| Fonction 8 | `fonction8-GPXuploader-parametrage.html` |
| Fonction 9 | `fonction9-CahierDesCharges-HUB-GPX-V2.html` |
| Fonction 10 | `fonction10-cloudhub-disque-virtuel.html` |

La capture confirme que les deux fichiers de la fonction 6 coexistent. Le menu peut donc proposer les deux entrées, idéalement avec les libellés « Fonction 6 — version 1 » et « Fonction 6 — version 2 » afin de rendre leur différence explicite.

**Écart entre les sources :** l'`index.html` contenu dans le ZIP est une ancienne version avec six liens génériques `fonction1.html` à `fonction6.html`. La capture d'écran montre un répertoire plus récent, mais ne donne pas le contenu HTML de son `index.html`. On peut confirmer la présence des fichiers renommés et de la version 2 ; on ne peut pas vérifier sur la seule capture que chaque `href` du menu pointe effectivement vers le bon fichier.

---

## 3. Backend Python et services associés

Le dossier `backend/` contient une API Python basée sur FastAPI, lancée sur `127.0.0.1:8001` par les scripts batch.

Fonctions identifiées dans `backend/main.py` :
- initialisation d'une base SQLite et stockage des paramètres ;
- chiffrement/déchiffrement de secrets avec Fernet ;
- stockage des identifiants Dropbox et gestion de leur renouvellement ;
- construction du flux OAuth Dropbox avec PKCE ;
- récupération des informations du compte Dropbox ;
- routes de santé `GET /` et `GET /health` ;
- état des stockages `GET /api/storage/status` ;
- enregistrement de la Dropbox App Key `POST /api/storage/dropbox/configure` ;
- démarrage OAuth `POST /api/storage/dropbox/connect` ;
- retour OAuth `GET /api/dropbox/callback` ;
- déconnexion `POST /api/storage/dropbox/disconnect`.

Dropbox est le seul fournisseur réellement raccordé dans le backend examiné. OneDrive et Google Drive sont indiqués comme non configurés/réservés.

**Périmètre constaté :** aucune route d'upload de fichier GPX n'apparaît dans les routes du backend de l'archive. Le backend prend en charge la configuration et l'authentification Dropbox, mais pas encore le transfert des traces.

## 4. Liens entre les pages et échanges

### 4.1 Navigation HTML

Les relations fonctionnelles attendues et les liens relevés sont à distinguer :

```text
index.html
 ├── fonction1-gpx-tools.html
 ├── fonction2-GPXduree-distance.html
 ├── fonction3-QualiteGPX.html
 ├── fonction4-GenereGPXmultiTracks.html
 ├── fonction5-AnalyseGPX2.html
 ├── fonction6-GPXplanifie-vers-GPXrealise1.html
 ├── fonction6-GPXplanifie-vers-GPXrealise2.html
 ├── fonction7-GPXuploader.html
 ├── fonction8-GPXuploader-parametrage.html
 ├── fonction9-CahierDesCharges-HUB-GPX-V2.html
 └── fonction10-cloudhub-disque-virtuel.html

fonction7-GPXuploader.html
 └── fonction8-GPXuploader-parametrage.html

fonction8-GPXuploader-parametrage.html
 └── retour vers la fonction 7
     (cible à contrôler/corriger : ancien lien dans l'archive vers
      dropbox_uploader.html, qui n'existe pas dans l'archive)
```

Les flèches depuis `index.html` représentent le menu attendu d'après les noms de fichiers visibles dans la capture et le bloc de liens fourni par l'utilisateur. Elles ne sont pas vérifiées dans le contenu de l'`index.html` de l'archive, qui est antérieur et contient encore des liens génériques.

Les outils 1 à 6 sont des pages autonomes : aucun lien direct entre ces outils n'a été identifié dans les fichiers de l'archive. La fonction 10 (CloudHub) est également indépendante des pages d'import et du backend.

### 4.2 Échanges avec le backend

```text
fonction7-GPXuploader.html
  └── GET /api/storage/status
             │
             ▼
       backend FastAPI
       (backend/main.py, port 8001)
             ▲
             │
fonction8-GPXuploader-parametrage.html
  ├── GET  /api/storage/status
  ├── POST /api/storage/dropbox/configure
  ├── POST /api/storage/dropbox/connect
  └── POST /api/storage/dropbox/disconnect

Dropbox OAuth
  └── GET /api/dropbox/callback
```

Les deux pages HUB partagent ainsi l'état de configuration/connexion Dropbox conservé côté serveur. Le flux OAuth revient au backend par la route callback.

### 4.3 Dépendances externes côté navigateur

- La fonction 1 utilise Leaflet pour afficher la carte (bibliothèque chargée depuis un CDN).
- La fonction 5 utilise JSZip pour produire une archive ZIP (bibliothèque chargée depuis un CDN).
- Les autres outils GPX analysés réalisent l'essentiel de leurs traitements dans le navigateur.

---

## 5. Parcours fonctionnels possibles

Ces parcours sont des regroupements logiques des outils ; ils ne signifient pas que les pages sont reliées entre elles automatiquement.

### Parcours A — Préparer et contrôler une trace
1. Fusionner/simplifier plusieurs traces avec la fonction 4.
2. Contrôler les statistiques et la cohérence avec la fonction 3.
3. Ouvrir la trace sur carte et la corriger si nécessaire avec la fonction 1.

### Parcours B — Analyser une trace
1. Calculer distance/durée avec la fonction 2.
2. Visualiser et examiner la trace avec la fonction 1.
3. Utiliser la fonction 3 pour obtenir des indicateurs statistiques complémentaires.

### Parcours C — Produire une trace réalisée à partir d'un parcours planifié
1. Charger le GPX planifié dans la fonction 6, version 1 ou version 2.
2. Définir la date/heure de départ et la vitesse moyenne.
3. Générer le GPX horodaté.
4. Comparer les résultats des deux versions avant de décider laquelle conserver à terme.

### Parcours D — Classer un lot de fichiers
1. Sélectionner un ensemble de GPX dans la fonction 5.
2. Lancer le traitement de renommage.
3. Récupérer l'archive ZIP produite.

### Parcours E — Préparer la centralisation des GPX
1. Ouvrir la fonction 8 et configurer/autoriser Dropbox.
2. Ouvrir la fonction 7 et sélectionner les fichiers et le chemin de destination.
3. Le transfert réel reste à développer/raccorder à une route backend d'upload.

### Parcours F — Explorer une organisation multi-cloud
1. Ouvrir la fonction 10.
2. Ajouter et organiser des espaces dans la représentation virtuelle.
3. Exporter la configuration JSON si nécessaire.
4. Garder à l'esprit que le prototype ne pilote pas réellement les espaces cloud.

---

## 6. État de maturité fonctionnelle

| Domaine | État constaté dans les sources |
|---|---|
| Lecture, édition et cartographie GPX | Outil navigateur substantiel |
| Analyse distance/durée | Outil dédié présent |
| Contrôle qualité GPX | Statistiques présentes ; critères à valider |
| Fusion et simplification | Outil présent |
| Renommage par lot et ZIP | Outil présent ; règles à tester |
| Conversion planifié vers réalisé | Deux variantes conservées |
| Import HUB GPX | Sélection/préparation présentes ; upload réel absent |
| Authentification Dropbox | Écran et backend présents |
| OneDrive / Google Drive | Réservés/non implémentés dans le code examiné |
| Disque virtuel multi-cloud | Prototype local utilisant `localStorage` |
| Menu du projet | Répertoire renommé confirmé par capture ; contenu du nouvel `index.html` non fourni |
| Cahier des charges V2 | Documentation de cadrage, plus large que le périmètre effectivement codé |

## 7. Points d'attention et chantiers de cohérence

1. **Vérifier le menu `index.html` actuel** : les noms de fichiers visibles sont connus, mais le code de l'index modifié n'est pas inclus dans l'archive initiale. Vérifier les onze destinations, dont les deux versions de la fonction 6.
2. **Rendre les deux versions de la fonction 6 explicites** : conserver les deux entrées avec des libellés distincts et documenter les différences après tests comparatifs.
3. **Corriger le lien de retour de la fonction 8** : l'archive contient une cible `dropbox_uploader.html` qui ne correspond pas au nom réel de la page d'import. Avec le renommage, la cible devrait être le nom actuel de la fonction 7.
4. **Terminer l'upload** : ajouter une route backend d'envoi et raccorder le bouton de la fonction 7.
5. **Clarifier le rôle de CloudHub** : le prototype n'est pas connecté au backend Dropbox et ne doit pas être confondu avec un explorateur cloud opérationnel.
6. **Distinguer exigences et réalisations** : le cahier des charges décrit une cible plus large que les fonctions actuellement codées.
7. **Harmoniser les navigations** : proposer des liens de retour vers le menu depuis les outils et, si pertinent, des liens entre outils au sein de parcours cohérents.

## 8. Cartographie fonctionnelle du projet

La cartographie ci-dessous est une organisation logique recommandée, fondée sur les pages existantes :

```text
HUB GPX — index.html
│
├── Outils de manipulation et d'analyse
│   ├── Fonction 1 : lire / modifier / cartographier
│   ├── Fonction 2 : analyser distance et durée
│   ├── Fonction 3 : contrôler la qualité
│   ├── Fonction 4 : fusionner / simplifier plusieurs GPX
│   ├── Fonction 5 : renommer un lot / produire un ZIP
│   ├── Fonction 6 v1 : planifié → réalisé
│   └── Fonction 6 v2 : planifié → réalisé (variante)
│
├── Import et stockage
│   ├── Fonction 7 : importer / préparer les fichiers
│   ├── Fonction 8 : paramétrer Dropbox
│   └── Backend FastAPI : configuration et OAuth Dropbox
│
├── Organisation multi-cloud
│   └── Fonction 10 : CloudHub (prototype local)
│
└── Documentation
    └── Fonction 9 : cahier des charges HUB GPX V2
```

## 9. Fichiers non HTML du projet

D'après l'archive :
- `backend/main.py` : API FastAPI et intégration OAuth Dropbox ;
- `backend/requirements.txt` : dépendances Python ;
- `backend/README-demarrage.txt` : consignes de démarrage du backend ;
- `backend/demarrer_backend_8001.bat` et `backend/redemarrer_backend_8001.bat` : lancement/redémarrage du backend ;
- `demarrer_backend_8001.bat` et `redemarrer_backend_8001.bat` à la racine : copies des scripts de lancement ;
- `demarrer_serveur.bat` et `stopper_serveur.bat` : gestion du serveur web local ;
- `publier_hub_gpx_git.ps1` : script PowerShell de publication Git ;
- `.gitignore` et `backend/.gitignore` : exclusions Git.

---

## Conclusion

HUB GPX est un ensemble d'outils de traitement de traces vélo qui évolue vers une plateforme de gestion centralisée. Les fonctions de manipulation, d'analyse, de fusion et de génération de GPX sont déjà matérialisées par des pages HTML indépendantes. Le menu de la capture montre que ces outils ont été renommés et regroupés, avec deux variantes de la fonction 6 volontairement conservées.

La brique de stockage est moins avancée : le paramétrage et l'authentification Dropbox existent, mais le transfert effectif des GPX n'est pas encore présent dans le backend examiné. CloudHub reste pour sa part un prototype de représentation locale multi-cloud.

**Priorités raisonnables pour la reprise :**
1. vérifier et stabiliser les liens du menu vers les onze pages ;
2. corriger les liens internes après renommage ;
3. comparer les deux versions de la fonction 6 sur des GPX identiques ;
4. terminer le transfert de fichiers vers le stockage ;
5. décider comment intégrer CloudHub à la gestion réelle des stockages.
