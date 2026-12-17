# HUB GPX — Analyse fonctionnelle, état actuel et feuille de route

**Version :** 16 décembre 2026  
**Statut :** document de référence consolidé — version de travail  
**Périmètre :** inventaire des fonctions existantes, état technique observé, concepts métier, exigences cibles, améliorations recherchées et décisions restant à prendre.

---

## 1. Objet et ambition du projet

Le projet **Projet09-HubGpx** rassemble historiquement plusieurs pages HTML indépendantes destinées à manipuler, analyser, transformer, organiser et visualiser des fichiers GPX issus de déplacements à vélo.



L'ambition est de faire évoluer ce « couteau suisse GPX » vers un véritable **HUB de gestion de l'historique des déplacements** : un ensemble cohérent d'outils capable de travailler sur les fichiers GPX, de réparer des enregistrements incomplets, de préserver les données d'origine, de constituer des archives annuelles ou globales (*lifetime*) et de permettre l'exploration cartographique de l'historique.

Le projet doit progresser sans régression. Les outils existants ne doivent pas être supprimés ou fusionnés prématurément : leurs comportements et spécificités doivent d'abord être compris, testés et comparés.

### 1.1 Les quatre dimensions du HUB

1. **Manipulation et analyse GPX** : lecture, visualisation, édition, calculs, contrôle qualité, fusion, découpage et simplification.
2. **Reconstitution et réparation** : compléter une trace réellement effectuée lorsque l'enregistrement GPS est incomplet, en distinguant les données mesurées des données estimées.
3. **Gestion et exploration de l'historique** : classement des fichiers, archivage, constitution de GPX annuels/lifetime, indexation et cartographie globale.
4. **Infrastructure et stockage** : import, backend, authentification cloud, stockage multi-fournisseurs et navigation commune.

### 1.2 Démarche retenue

La démarche doit rester progressive :

1. inventorier les fonctions et leurs comportements réels ;
2. identifier les données manipulées et leur provenance ;
3. valider les règles métier sur des fichiers représentatifs ;
4. définir les exigences fonctionnelles ;
5. concevoir les évolutions et l'architecture cible ;
6. implémenter par étapes, avec tests de non-régression.

Ce document distingue donc systématiquement :
- **Existant observé** : comportement identifié dans les fichiers, interfaces ou résultats communiqués ;
- **À vérifier** : comportement plausible ou partiellement documenté, qui nécessite un test ;
- **Cible / amélioration souhaitée** : capacité recherchée, pas nécessairement développée à ce jour.

---

## 2. Vocabulaire métier et nature des données

Une distinction fondamentale doit structurer le HUB : tous les fichiers GPX ne décrivent pas la même réalité. La présence ou l'absence d'horodatages ne suffit pas à déterminer la nature d'un parcours.

### 2.1 Itinéraire — parcours prévu ou projet

Un **itinéraire** représente un parcours prévu ou planifié. Il décrit principalement une succession ordonnée de coordonnées géographiques. Il peut aussi comporter des altitudes, des noms de points ou d'autres métadonnées.

Les horodatages de passage sont généralement absents : l'itinéraire décrit où passer, mais pas à quelle heure le cycliste y est effectivement passé.

Le terme **projet** peut être utilisé dans l'interface ou dans le vocabulaire courant pour désigner ce parcours avant réalisation. Pour éviter les ambiguïtés, le terme de donnée recommandé est « itinéraire planifié ».

### 2.2 Trace GPS réalisée — enregistrement mesuré

Une **trace GPS réalisée** correspond à un déplacement enregistré par un appareil GPS ou une application, par exemple un compteur Garmin.

Elle contient des coordonnées et, généralement, un horodatage pour chaque point enregistré. Ces informations permettent notamment de calculer les heures de passage, les intervalles entre points, la durée et les vitesses.

Les coordonnées et horodatages issus de l'appareil constituent des données mesurées. Ils doivent être préservés lors des opérations de traitement, sauf demande explicite de modification.

### 2.3 Trace reconstituée — déplacement réel complété

Une **trace reconstituée** correspond à un parcours réellement effectué, mais dont une partie de l'enregistrement GPS a été perdue, interrompue ou rendue inexploitable.

Exemple : lors d'un voyage à vélo de Dieppe à Caen en trois jours (Dieppe — Étretat — Le Havre — Deauville — Caen), une panne de batterie du compteur a empêché l'enregistrement des vingt derniers kilomètres. L'objectif est de reconstituer la portion manquante à partir de l'itinéraire correspondant, d'une date, d'une heure de départ et d'une vitesse moyenne estimée, puis de l'ajouter au reste du parcours.

Il ne s'agit pas de fabriquer un parcours fictif : il s'agit de réparer ou compléter l'historique d'un déplacement effectivement réalisé.

Les informations doivent conserver une provenance identifiable :
- points mesurés et horodatages enregistrés par le GPS ;
- points reconstitués et horaires estimés ;
- le cas échéant, points issus d'un itinéraire de référence.

### 2.4 Données temporelles et classification

La présence de balises `<time>` est un indice structurel, mais ne prouve pas qu'une trace a été enregistrée par un GPS. Un itinéraire peut avoir reçu des horaires calculés, notamment par un outil de génération ou de reconstitution.

Le HUB doit donc distinguer autant que possible :
- la **nature du parcours** : itinéraire planifié, trace réalisée, trace reconstituée ;
- la **provenance des points** : mesurés, reconstitués, issus d'une source de référence ;
- la **nature des horaires** : enregistrés, estimés, recalculés ou absents.

Une classification automatique fondée uniquement sur la présence ou l'absence des balises temporelles serait insuffisante.

### 2.5 Métadonnées de provenance à préserver

À terme, il serait souhaitable de pouvoir identifier, pour une trace ou une portion :
- son type (planifiée, réalisée, reconstituée) ;
- sa source ou son fichier d'origine ;
- la date de création ou de traitement ;
- les portions et points concernés par une reconstitution ;
- la méthode et les paramètres ayant servi à estimer les horaires ;
- les éventuelles transformations appliquées.

Le standard GPX ne fournit pas nécessairement à lui seul un modèle complet pour toutes ces informations. Le mode de conservation (métadonnées GPX, extensions, catalogue externe ou combinaison) reste à définir.

---

## 3. Inventaire des fonctions existantes

Les descriptions ci-dessous combinent l'analyse du code de l'archive `Projet09-HubGpx.zip`, les noms de fichiers plus récents visibles dans la capture du répertoire et les observations d'interface communiquées ensuite.

**Attention aux versions :** l'archive contient des noms antérieurs au renommage. La capture montre des fichiers renommés `fonction1-...` à `fonction10-...` et deux versions de la fonction 6. Le nouvel `index.html` visible dans la capture n'était pas inclus dans l'archive : son contenu exact et ses liens ne peuvent donc pas être certifiés sur cette seule base.

### Fonction 1 — `fonction1-gpx-tools.html`

**Ancien nom :** `gpx-tools.html`  
**Rôle :** manipulation individuelle, édition et visualisation cartographique d'un fichier GPX.

Fonctionnalités identifiées :
- ouverture et lecture d'un fichier GPX local ;
- extraction des points, coordonnées et horodatages ;
- affichage du nom de la trace, du nombre de points, de la distance, de la durée et des coordonnées de départ et d'arrivée ;
- calcul des distances entre points, notamment avec la formule de Haversine ;
- affichage de la trace sur une carte avec Leaflet / OpenStreetMap ;
- inversion du sens de la trace ;
- traitement des horaires associés aux points lors de l'inversion ;
- modification de la date et de l'heure de départ ;
- recalcul des horaires des points en conservant les intervalles ;
- réinitialisation des modifications ;
- export/téléchargement du GPX modifié.

Le traitement du fichier est réalisé dans le navigateur ; le texte de la page indique que le GPX n'est pas envoyé au serveur. Leaflet est chargé depuis un CDN.

**Rôle dans le HUB :** outil de consultation, visualisation cartographique et correction ponctuelle d'une trace existante.

**Évolutions possibles :**
- adapter les commandes à la nature du fichier (itinéraire sans temps, trace enregistrée, trace reconstituée) ;
- mieux expliciter les opérations qui modifient les horaires ;
- permettre de découper et assembler des portions tout en préservant les discontinuités ;
- rendre visibles les données mesurées et estimées si leur provenance est disponible.

### Fonction 2 — `fonction2-GPXduree-distance.html`

**Ancien nom :** `GPXduree-distance.html`  
**Rôle :** analyse rapide des distances et des temps entre points.

Fonctionnalités identifiées :
- sélection d'un fichier GPX ;
- lecture et analyse du XML ;
- parcours des pistes et segments ;
- calcul des distances successives entre points avec Haversine ;
- calcul de moyennes/statistiques via `computeAverages` ;
- lancement de l'analyse depuis l'interface.

L'interface porte le titre « Analyse d'un fichier GPX Multi-Pistes ». Un exemple communiqué affiche 897 points, une distance moyenne entre points de 20,2 m et une durée moyenne entre points de 3,6 s.

**Rôle dans le HUB :** fournir rapidement des métriques simples de distance et de temps.

**Évolution envisagée :** la fonction 2 pourrait éventuellement être intégrée à la fonction 3, à condition de conserver un accès direct à une analyse rapide et lisible. Aucune fusion ne doit être décidée avant comparaison des usages et des résultats.

### Fonction 3 — `fonction3-QualiteGPX.html`

**Ancien nom :** `QualiteGPX.html`  
**Rôle :** analyse statistique et contrôle de la qualité d'un GPX.

Fonctionnalités identifiées dans le code et l'interface :
- déclenchement de l'analyse à la sélection d'un fichier ;
- calcul des distances entre points ;
- calcul de statistiques à partir de tableaux de valeurs avec une fonction de type `stats(array)` ;
- affichage du nombre de pistes et du nombre total de points ;
- distance totale ;
- distance moyenne, minimale et maximale entre points ;
- temps moyen, minimal et maximal entre points ;
- affichage d'anomalies détectées.

Deux exemples ont été examinés :

| Indicateur | Itinéraire Dieppe–Rouen | Retour vélotaf |
|---|---:|---:|
| Nombre de pistes | 1 | 1 |
| Nombre de points | 6 303 | 897 |
| Distance totale | 236,63 km | 18,13 km |
| Distance moyenne | 37,55 m | 20,24 m |
| Distance minimale | 0,31 m | 0,13 m |
| Distance maximale | 1 107,59 m | 289,25 m |
| Temps moyen | 0,00 s | 3,64 s |
| Temps minimal | 0,00 s | 0,02 s |
| Temps maximal | 0,00 s | 52,07 s |
| Anomalies affichées | Aucune | Aucune |

Le premier fichier est structurellement un itinéraire sans horodatages : les temps à zéro indiquent que les données temporelles sont absentes, et non que le trajet aurait duré zéro seconde. Le second fichier possède des horodatages sur ses points ; sa durée entre le premier et le dernier point est d'environ 54 min 23,54 s.

La fonction 3 apparaît comme une version plus élaborée de la fonction 2. Toutefois, la présence de calculs statistiques ne prouve pas l'existence d'une grille exhaustive de détection de toutes les anomalies GPX.

**Évolutions recherchées :**
- adapter les contrôles à la nature du fichier ;
- distinguer absence de temps et durée nulle ;
- identifier les sauts spatiaux, temporels ou incohérences de vitesse ;
- contextualiser les alertes : une grande distance entre points peut être normale sur un itinéraire peu détaillé ;
- différencier les anomalies bloquantes, les avertissements et les simples indicateurs ;
- expliquer les anomalies et leur localisation dans la trace.

### Fonction 4 — `fonction4-GenereGPXmultiTracks.html`

**Ancien nom :** `GenereGPXmultiTracks.html`  
**Rôle constaté :** fusion de plusieurs fichiers GPX et simplification par réduction du nombre de points.

Éléments identifiés :
- sélection de plusieurs fichiers GPX ;
- lecture et extraction des pistes et segments ;
- choix d'un facteur de simplification : 1/1 (tous les points), 1/2, 1/3 ou 1/5 ;
- commande « Fusionner et Simplifier » ;
- génération d'un nouveau contenu GPX ;
- affichage du code GPX résultant dans une fenêtre ;
- l'analyse du code de l'archive identifie une génération et un téléchargement du fichier produit.

Une observation d'interface ultérieure n'a pas permis de confirmer la présence d'un bouton d'export visible. Ce point doit donc être recontrôlé dans la version actuelle : le code de l'archive et l'interface observée ne suffisent pas à certifier que le parcours d'export est toujours clair et accessible.

**Point technique majeur à vérifier :** la fusion peut conserver plusieurs pistes indépendantes, regrouper plusieurs segments dans une piste ou concaténer les points. Ces opérations n'ont pas les mêmes conséquences.

**Importance stratégique :** cette fonction est appelée à devenir un pilier du HUB. L'objectif est de pouvoir constituer un GPX annuel, voire un GPX « lifetime » regroupant l'ensemble de l'historique.

La fusion doit préserver la structure et l'identité des déplacements, leurs dates, leurs horaires et leurs discontinuités. Elle ne doit jamais relier artificiellement deux portions de parcours.

### Fonction 5 — `fonction5-AnalyseGPX2.html`

**Ancien nom :** `AnalyseGPX2.html`  
**Rôle :** traitement et renommage de fichiers GPX par lot, avec production d'une archive ZIP.

Éléments identifiés :
- sélection de plusieurs fichiers ;
- traitement du lot par `processFiles()` ;
- utilisation de JSZip chargé depuis un CDN ;
- interface intitulée « Renommer des fichiers GPX » ;
- commande de génération d'un ZIP ;
- génération d'une archive ZIP contenant les fichiers traités/renommés.

Il faut distinguer :
- le regroupement de plusieurs fichiers GPX dans une archive ZIP ;
- la fusion de leurs contenus dans un fichier GPX unique.

Rien dans les éléments observés ne permet d'affirmer que la fonction 5 crée un GPX fusionné.

**À vérifier :**
- règles exactes de renommage ;
- gestion des doublons ;
- conservation des extensions et des métadonnées ;
- structure et contenu exacts du ZIP ;
- comportement sur des noms identiques ou des fichiers mal formés.

**Rôle dans le HUB :** préparer et organiser les archives originales et les lots de fichiers.

### Fonction 6 — version 1 — `fonction6-GPXplanifie-vers-GPXrealise1.html`

**Ancien nom :** `gpx_planifie_vers_realise1.html`  
**Rôle métier :** attribuer une chronologie théorique à une géométrie de parcours.

Fonctionnalités identifiées :
- chargement d'un GPX planifié ;
- saisie d'une date et d'une heure de départ ;
- saisie d'une vitesse moyenne (valeur initiale visible dans le code : 20 km/h) ;
- calcul des distances successives entre points ;
- génération d'horodatages à partir des distances et de la vitesse moyenne ;
- création et téléchargement d'un nouveau GPX.

Cette fonction peut servir à donner une chronologie estimée à un itinéraire, mais son usage métier important est la reconstitution d'une portion manquante d'un déplacement réellement effectué.

Les horaires calculés sont estimés et ne doivent pas être présentés comme des horaires effectivement enregistrés par le compteur.

### Fonction 6 — version 2 — `fonction6-GPXplanifie-vers-GPXrealise2.html`

**Ancien nom :** `gpx_planifie_vers_realise (3).html`  
**Rôle :** seconde version du convertisseur planifié vers réalisé.

La page poursuit le même objectif général :
- chargement d'un GPX planifié ;
- définition d'un départ et d'une vitesse moyenne ;
- calcul des distances entre points ;
- génération d'horodatages ;
- production d'un fichier GPX téléchargeable.

Cette variante possède un code plus développé que la version 1 dans l'archive et une gestion du chargement de fichier différente.

**Statut :** les deux variantes coexistent volontairement dans le répertoire observé. Il ne faut pas considérer l'une comme un doublon accidentel ni supprimer l'autre sans comparaison.

**Rôle métier à clarifier :** la génération d'horaires sur tout un itinéraire et la reconstitution d'une portion manquante sont proches techniquement, mais ne correspondent pas nécessairement au même parcours utilisateur. Il faudra déterminer si les deux versions ont des différences fonctionnelles ou si l'une peut devenir la base d'un outil de reconstitution plus explicite.

**Amélioration essentielle :** permettre, à terme, d'intégrer proprement la portion reconstituée à la trace originale, en conservant la provenance des points et en évitant les doublons ou les liaisons artificielles.

### Fonction 7 — `fonction7-GPXuploader.html`

**Ancien nom :** `gpx_uploader.html`  
**Rôle :** écran d'import et de préparation de fichiers dans HUB GPX.

Fonctionnalités identifiées :
- interrogation de l'état du stockage via `GET /api/storage/status` ;
- saisie et nettoyage d'un chemin de destination ;
- sélection de fichiers via le navigateur ;
- prise en charge d'une zone de glisser-déposer ;
- affichage des fichiers sélectionnés et de leur taille ;
- possibilité de vider la sélection ;
- affichage des emplacements et états de stockage ;
- lien vers l'écran de paramétrage des stockages.

**Limite explicite :** dans la version examinée, le transfert effectif des fichiers vers le stockage n'est pas raccordé à une API d'upload. L'écran prépare la sélection, mais ne réalise pas encore un véritable envoi vers Dropbox.

### Fonction 8 — `fonction8-GPXuploader-parametrage.html`

**Ancien nom :** `gpx_uploader_parametrage.html`  
**Rôle :** paramétrage des fournisseurs de stockage.

Fonctionnalités identifiées :
- saisie et enregistrement de la Dropbox App Key ;
- consultation de l'état de configuration et de connexion ;
- démarrage de l'authentification OAuth Dropbox ;
- gestion du retour OAuth (succès ou erreur) dans les paramètres de l'URL ;
- déconnexion Dropbox ;
- appels au backend par une fonction commune de type `apiRequest()`.

Dropbox est le seul fournisseur réellement raccordé dans le backend examiné. OneDrive et Google Drive apparaissent comme emplacements réservés, sans intégration opérationnelle identifiée.

**Lien de navigation à vérifier :** dans la version contenue dans le ZIP, le lien de retour vers l'import cible `dropbox_uploader.html`, alors que le fichier présent est `gpx_uploader.html`. Après renommage, la cible attendue devrait être `fonction7-GPXuploader.html`, sous réserve du nom effectivement utilisé dans le répertoire actuel.

### Fonction 9 — `fonction9-CahierDesCharges-HUB-GPX-V2.html`

**Ancien nom :** `Cahier_des_charges_HUB_GPX_V2.html`  
**Rôle :** document de cadrage fonctionnel et technique, et non outil de manipulation GPX.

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

Les fonctionnalités décrites dans le cahier des charges sont des objectifs ou exigences. Leur présence dans ce document ne prouve pas qu'elles sont déjà développées.

### Fonction 10 — `fonction10-cloudhub-disque-virtuel.html`

**Ancien nom :** `cloudhub_disque_virtuel.html`  
**Rôle :** prototype de disque virtuel multi-cloud.

Fonctionnalités identifiées :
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

La capture du répertoire montre un `index.html` à la racine ainsi que les fichiers renommés. Le menu attendu doit donner accès aux onze pages suivantes :

| Entrée | Fichier cible |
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

L'`index.html` contenu dans le ZIP est une ancienne version avec six liens génériques `fonction1.html` à `fonction6.html`. La capture montre un répertoire plus récent, mais ne fournit pas le contenu HTML de son `index.html`. On ne peut donc pas certifier que chaque `href` du menu actuel pointe correctement vers le fichier correspondant.

---

## 4. Backend, stockage et dépendances techniques

### 4.1 Backend Python / FastAPI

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

Dropbox est le seul fournisseur réellement raccordé dans le backend examiné. OneDrive et Google Drive sont indiqués comme non configurés ou réservés.

**Périmètre constaté :** aucune route d'upload de fichier GPX n'apparaît dans les routes du backend de l'archive. Le backend prend en charge la configuration et l'authentification Dropbox, mais pas encore le transfert des traces.

### 4.2 Échanges entre les pages et le backend

```text
index.html
  ├── fonction7-GPXuploader.html
  │     └── GET /api/storage/status
  │
  └── fonction8-GPXuploader-parametrage.html
        ├── GET  /api/storage/status
        ├── POST /api/storage/dropbox/configure
        ├── POST /api/storage/dropbox/connect
        └── POST /api/storage/dropbox/disconnect

Dropbox OAuth
  └── GET /api/dropbox/callback

Backend FastAPI — 127.0.0.1:8001
  ├── SQLite : paramètres
  └── Fernet : protection des secrets
```

Les fonctions 7 et 8 partagent l'état de configuration/connexion Dropbox conservé côté serveur. Le flux OAuth revient au backend par la route callback.

### 4.3 Dépendances côté navigateur

- Fonction 1 : Leaflet pour la carte, chargé depuis un CDN.
- Fonction 5 : JSZip pour produire une archive ZIP, chargé depuis un CDN.
- Les autres outils GPX examinés réalisent l'essentiel de leurs traitements dans le navigateur.

### 4.4 Scripts et fichiers techniques recensés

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

## 5. Règles structurantes de fusion et d'archivage

La fusion est un sujet central du futur HUB. Il faut distinguer plusieurs structures GPX possibles et ne jamais perdre la signification des discontinuités.

### 5.1 Un fichier GPX contenant plusieurs pistes

Un même fichier peut contenir plusieurs pistes (`trk`). Chaque piste conserve son identité, son nom éventuel, ses points et ses horaires.

Cette structure est adaptée à un archivage annuel ou lifetime : un fichier physique commun, mais des déplacements qui restent séparés.

### 5.2 Une piste contenant plusieurs segments

Une piste (`trk`) peut contenir plusieurs segments (`trkseg`). Cela permet de représenter des portions discontinues appartenant à une même activité ou journée.

Exemple :
- vélo de A vers B ;
- trajet en train de B vers C, non enregistré à vélo ;
- reprise du vélo de C vers D.

La représentation peut contenir un premier segment A–B et un second segment C–D, avec leurs horaires respectifs. Aucun segment GPS ne doit relier B à C.

### 5.3 Plusieurs pistes pour plusieurs déplacements d'une journée

Une autre représentation possible consiste à conserver deux pistes distinctes dans la même journée : une piste A–B et une piste C–D.

Pour l'archivage, cette solution peut mieux préserver l'identité de chaque déplacement. Le choix entre plusieurs pistes et plusieurs segments doit être explicite dans le HUB et validé par des tests de compatibilité avec les logiciels de visualisation utilisés.

### 5.4 Règles impératives de fusion

Toute opération de fusion doit respecter les règles suivantes :
1. conserver les dates et les horodatages d'origine ;
2. ne pas recalculer les heures des traces réellement enregistrées ;
3. ne pas créer de liaison géographique fictive entre des portions discontinues ;
4. préserver les noms et l'identité des pistes et des segments ;
5. ne pas mélanger les points de journées différentes ;
6. conserver les altitudes et autres informations disponibles lorsque cela est possible ;
7. permettre de retrouver chaque journée et chaque déplacement à l'intérieur du fichier global ;
8. ne pas confondre fusion de fichiers, fusion de pistes et concaténation de points ;
9. conserver une traçabilité suffisante pour retrouver les fichiers sources.

### 5.5 Archives annuelles et lifetime

Deux niveaux d'agrégation sont envisagés :
- **Archive annuelle** : regroupe les déplacements d'une année donnée, en conservant leur structure et leur identité.
- **Archive lifetime** : regroupe l'ensemble de l'historique disponible, sans fusionner artificiellement les déplacements.

Le fichier GPX global ne doit pas devenir l'unique moyen de retrouver les informations. Un catalogue ou index externe sera probablement nécessaire pour faciliter la recherche, les filtres et l'accès à chaque journée ou déplacement.

---

## 6. Simplification intelligente des traces

La réduction actuelle par prélèvement régulier (un point sur deux, trois ou cinq) est simple, mais elle peut supprimer des points importants, notamment dans les virages.

Le besoin est de réduire fortement le volume des archives tout en conservant une représentation géographique pertinente.

### 6.1 Quatre niveaux de représentation envisagés

| Niveau | Nom proposé | Objectif |
|---|---|---|
| 0 | Original | Conserver tous les points de l'enregistrement GPS |
| 1 | Fidèle | Réduction légère, parcours très proche de l'original |
| 2 | Synthétique | Conserver les grandes courbes et changements de direction |
| 3 | Schématique | Représentation très simplifiée, éventuellement un segment départ–arrivée |

Ces niveaux sont des propositions de travail, pas encore une spécification définitive.

### 6.2 Adapter la densité à la géométrie

Le nombre de points conservés doit dépendre de la complexité du parcours :
- forte réduction sur une longue ligne droite ;
- davantage de points dans les virages et les portions sinueuses ;
- conservation des changements importants de direction ;
- conservation des points de départ et d'arrivée ;
- attention particulière aux intersections ou changements de route significatifs.

Douglas–Peucker constitue un candidat pour la simplification géométrique. Visvalingam–Whyatt peut également être étudié. Une simplification adaptative pourrait faire varier la tolérance selon le niveau de détail souhaité et la complexité locale.

Si l'objectif est de coller exactement au réseau routier, la simplification géométrique ne suffit pas nécessairement : un rapprochement avec un réseau routier cartographique serait un chantier distinct.

### 6.3 Séparer fidélité géographique et fidélité temporelle

La simplification géographique et la conservation des données temporelles sont deux sujets différents.

Pour les points conservés :
- garder leurs coordonnées d'origine ;
- garder leurs horodatages d'origine lorsqu'ils existent ;
- ne pas inventer d'horaires intermédiaires ;
- préserver le départ et l'arrivée ;
- préserver les ruptures de segments.

Les indicateurs réels du trajet (distance mesurée, durée réelle, heures de départ et d'arrivée) doivent être conservés séparément de ceux recalculés sur la géométrie simplifiée. La distance d'une polyligne simplifiée peut être différente de la distance réellement parcourue.

### 6.4 Ne jamais altérer les originaux

Les fichiers GPX originaux doivent rester intacts. Les archives optimisées doivent pouvoir être régénérées à partir des originaux si les algorithmes ou les paramètres de simplification évoluent.

Organisation en trois niveaux envisagée :
1. **Originaux** : archives sources complètes et intouchables.
2. **Archives optimisées** : versions annuelles ou lifetime simplifiées.
3. **Fichiers de travail** : extraits ou copies temporaires utilisés pour les manipulations et analyses.

---

## 7. Visualisation cartographique de l'historique

Les premières versions du projet permettaient déjà d'afficher de nombreuses traces vélo sur une carte couvrant une grande partie de l'Europe.

La capture communiquée montre des parcours représentés par couleurs. L'utilisateur précise que chaque journée, ou chaque trace à l'intérieur d'une journée, apparaît sous deux couleurs. La signification exacte de cette bichromie reste à documenter.

### 7.1 Objectifs fonctionnels

La visualisation historique devrait permettre de :
- afficher toutes les traces d'un historique annuel ou lifetime sur une carte unique ;
- distinguer visuellement les journées et les déplacements ;
- filtrer par année, mois, voyage ou journée ;
- sélectionner une trace et retrouver ses informations ;
- afficher notamment son nom, sa date, sa distance, sa durée et ses heures de départ et d'arrivée ;
- zoomer automatiquement sur une trace sélectionnée ;
- masquer ou réafficher certaines traces ;
- accéder à la fiche détaillée d'un déplacement depuis la carte.

### 7.2 Préserver la logique de représentation existante

Les couleurs ne sont pas nécessairement définies par le standard GPX de base. Elles peuvent relever du logiciel d'affichage ou d'extensions. Il faudra vérifier comment les premières versions attribuent les deux couleurs et préserver cette logique si elle est utile.

### 7.3 Séparer archive, catalogue et carte

Une distinction d'architecture est souhaitable entre :
- **fichier GPX d'archive** : conserve les données ;
- **catalogue/index des trajets** : facilite les recherches et filtres ;
- **visualisation cartographique** : affiche les traces sélectionnées.

Cette séparation évitera de devoir parcourir et interpréter l'intégralité d'un très gros GPX à chaque interaction avec la carte.

---

## 8. Organisation fonctionnelle cible

Le regroupement des fonctions existantes pourrait progressivement conduire à une architecture modulaire. Il s'agit d'une cible fonctionnelle, pas d'une décision d'implémentation immédiate.

### 8.1 Couteau suisse GPX

Outil central de manipulation :
- charger et examiner un GPX ;
- inverser une trace ;
- modifier ou corriger les données temporelles ;
- fusionner des fichiers ;
- préserver ou organiser les pistes et segments ;
- découper et assembler des portions ;
- simplifier une trace ;
- exporter le résultat.

### 8.2 Analyse GPX

- statistiques de distance et de durée ;
- distances et temps entre points ;
- contrôles de qualité ;
- détection et qualification d'anomalies ;
- analyses adaptées aux itinéraires, traces réalisées et traces reconstituées.

La fonction 2 pourrait éventuellement être intégrée à la fonction 3, en conservant une analyse rapide.

### 8.3 Reconstitution de traces

- compléter une trace interrompue ;
- utiliser un itinéraire pour reconstruire une portion manquante ;
- attribuer des horaires estimés ;
- distinguer clairement les données mesurées des données reconstituées ;
- assembler la portion reconstruite avec la trace source ;
- éviter les doublons, les chevauchements et les liaisons artificielles.

### 8.4 Gestion et archivage GPX

- organiser les fichiers originaux ;
- renommer et regrouper les fichiers ;
- générer des archives ZIP ;
- construire des GPX annuels et lifetime ;
- conserver un index des journées et déplacements ;
- régénérer les archives optimisées à partir des originaux.

### 8.5 Exploration cartographique

- afficher l'historique global ;
- filtrer et sélectionner les trajets ;
- préserver la distinction visuelle des journées et des traces ;
- relier la carte au catalogue et aux informations détaillées.

### 8.6 Import et stockage

- sélectionner et importer des fichiers ;
- gérer les chemins et destinations ;
- connecter les fournisseurs cloud ;
- synchroniser les fichiers ;
- suivre l'état des transferts et les erreurs ;
- préserver la réversibilité et la maîtrise des données.

Les fonctions 7 à 10 constituent le socle historique de cette dimension, mais leur niveau d'intégration opérationnelle reste limité dans les sources examinées.

---

## 9. Parcours fonctionnels possibles

Ces parcours sont des regroupements logiques des outils ; ils ne signifient pas que les pages sont reliées entre elles automatiquement.

### Parcours A — Préparer et contrôler une trace

1. Fusionner/simplifier plusieurs traces avec la fonction 4.
2. Contrôler les statistiques et la cohérence avec la fonction 3.
3. Ouvrir la trace sur carte et la corriger si nécessaire avec la fonction 1.

### Parcours B — Analyser une trace

1. Calculer distance/durée avec la fonction 2.
2. Visualiser et examiner la trace avec la fonction 1.
3. Utiliser la fonction 3 pour obtenir des indicateurs statistiques complémentaires.

### Parcours C — Reconstituer une portion manquante

1. Charger la trace GPS réellement enregistrée et l'itinéraire de référence.
2. Identifier précisément la portion manquante et les points de raccordement.
3. Définir la date, l'heure de départ et les hypothèses nécessaires à l'estimation.
4. Générer les horaires estimés pour la portion reconstituée.
5. Intégrer cette portion à la trace réelle sans créer de liaison artificielle.
6. conserver la provenance des points et exporter un nouveau fichier, sans modifier l'original.

Les étapes d'intégration et de traçabilité sont des évolutions souhaitées, pas des capacités confirmées des versions actuelles de la fonction 6.

### Parcours D — Classer un lot de fichiers

1. Sélectionner un ensemble de GPX dans la fonction 5.
2. Lancer le traitement de renommage.
3. Récupérer l'archive ZIP produite.
4. Vérifier le contenu et conserver les originaux.

### Parcours E — Constituer une archive annuelle ou lifetime

1. Partir des GPX originaux.
2. analyser leur structure et leur nature ;
3. préserver les pistes, segments, dates et discontinuités ;
4. appliquer éventuellement une simplification choisie ;
5. générer le GPX d'archive ;
6. mettre à jour le catalogue des journées et déplacements ;
7. contrôler le résultat sur la carte.

Ce parcours est une cible à construire autour de la fonction 4 et des outils de gestion.

### Parcours F — Préparer la centralisation des GPX

1. Ouvrir la fonction 8 et configurer/autoriser Dropbox.
2. Ouvrir la fonction 7 et sélectionner les fichiers et le chemin de destination.
3. Le transfert réel reste à développer/raccorder à une route backend d'upload.

### Parcours G — Explorer une organisation multi-cloud

1. Ouvrir la fonction 10.
2. Ajouter et organiser des espaces dans la représentation virtuelle.
3. Exporter la configuration JSON si nécessaire.
4. Garder à l'esprit que le prototype ne pilote pas réellement les espaces cloud.

---

## 10. État de maturité fonctionnelle constaté

| Domaine | État constaté dans les sources |
|---|---|
| Lecture, édition et cartographie GPX | Outil navigateur substantiel |
| Analyse distance/durée | Outil dédié présent |
| Contrôle qualité GPX | Statistiques présentes ; critères à valider |
| Fusion et simplification | Outil présent ; structure exacte de fusion à tester |
| Renommage par lot et ZIP | Outil présent ; règles et contenu à tester |
| Conversion planifié vers réalisé | Deux variantes conservées |
| Reconstitution avec traçabilité des portions | Besoin identifié ; intégration complète non confirmée |
| Archives annuelles/lifetime | Objectif fonctionnel ; chaîne complète non confirmée |
| Catalogue/index des déplacements | Besoin identifié ; format et implémentation à définir |
| Cartographie historique globale | Capacité antérieure évoquée ; fonctionnement et bichromie à documenter |
| Import HUB GPX | Sélection/préparation présentes ; upload réel absent dans le code examiné |
| Authentification Dropbox | Écran et backend présents |
| OneDrive / Google Drive | Réservés/non implémentés dans le code examiné |
| Disque virtuel multi-cloud | Prototype local utilisant `localStorage` |
| Menu du projet | Répertoire renommé confirmé par capture ; contenu du nouvel `index.html` non fourni |
| Cahier des charges V2 | Documentation de cadrage, plus large que le périmètre effectivement codé |

---

## 11. Exigences structurantes à retenir

Les principes suivants doivent guider les évolutions du HUB :

1. **Ne jamais perdre ni écraser les originaux.**
2. **Préserver les dates et heures réelles des traces enregistrées.**
3. **Identifier les données reconstituées et leurs horaires estimés.**
4. **Distinguer itinéraire planifié, trace réalisée et trace reconstituée.**
5. **Ne pas classer automatiquement un fichier sur la seule présence de balises temporelles.**
6. **Préserver les journées, pistes et segments lors des fusions.**
7. **Ne jamais créer de liaison GPS fictive entre deux portions discontinues.**
8. **Conserver les métadonnées, altitudes et informations utiles lorsque cela est possible.**
9. **Simplifier selon la géométrie, et non par simple prélèvement uniforme, pour les niveaux optimisés.**
10. **Séparer la fidélité géographique de la fidélité temporelle.**
11. **Conserver séparément les métriques calculées sur l'original et celles calculées sur une version simplifiée.**
12. **Pouvoir produire des archives annuelles et lifetime de volume maîtrisé.**
13. **Permettre de retrouver chaque journée et chaque déplacement à l'intérieur d'une archive globale.**
14. **Maintenir une cartographie de l'ensemble de l'historique avec filtres et accès aux détails.**
15. **Faire évoluer le projet sans régression et sans supprimer les outils historiques avant validation de leurs remplaçants.**
16. **Distinguer clairement les fonctions opérationnelles, les prototypes et les fonctionnalités seulement envisagées.**

---

## 12. Points restant à vérifier ou à décider

### 12.1 Vérifications sur les outils existants

- Vérifier le contenu et les liens de l'`index.html` actuel.
- Corriger le lien de retour de la fonction 8 vers la fonction 7 si nécessaire.
- Comparer les deux versions de la fonction 6 sur les mêmes fichiers GPX et documenter leurs différences.
- Vérifier le comportement exact de la fonction 4 : pistes conservées, segments créés ou concaténation des points.
- Vérifier la présence et le fonctionnement d'un véritable export dans la fonction 4.
- Vérifier le contenu exact du ZIP généré par la fonction 5.
- Tester les fonctions 2 et 3 sur des itinéraires sans temps, des traces horodatées et des fichiers multi-pistes.
- Vérifier le comportement de la fonction 6 lors de l'intégration d'une portion reconstruite à une trace existante.
- Documenter les limites des formats et logiciels utilisés pour relire les GPX produits.

### 12.2 Décisions métier et de format

- Choisir entre plusieurs pistes ou plusieurs segments pour représenter plusieurs déplacements d'une même journée, ou permettre les deux selon le cas.
- Définir les règles de raccordement d'une portion reconstituée à une trace réelle.
- Définir comment représenter et conserver la provenance des points mesurés et estimés.
- Définir les niveaux, algorithmes et tolérances de simplification.
- Déterminer les métadonnées nécessaires pour les archives annuelles et lifetime.
- Définir le format et le contenu du catalogue permettant de retrouver les trajets dans les archives.
- Documenter la signification des deux couleurs utilisées dans la cartographie historique.
- Déterminer comment préserver les informations spécifiques aux logiciels ou extensions GPX.

### 12.3 Chantiers techniques

- Terminer le transfert effectif des fichiers vers Dropbox.
- Définir la gestion des erreurs, des reprises et des doublons lors des imports.
- Clarifier le rôle de CloudHub et son éventuel raccordement aux stockages réels.
- Évaluer les besoins de stockage et de performance pour les archives lifetime.
- Définir les tests de non-régression et les jeux de fichiers de référence.
- Harmoniser la navigation entre les pages et proposer des retours au menu.

---

## 13. Feuille de route proposée

Cette feuille de route organise les travaux par dépendance et par risque. Elle ne constitue pas un engagement de calendrier.

### Étape 1 — Stabiliser et documenter l'existant

- contrôler le menu et les liens ;
- corriger les navigations cassées ;
- comparer les deux versions de la fonction 6 ;
- tester les fonctions 2, 3, 4 et 5 sur des fichiers représentatifs ;
- constituer un petit jeu de GPX de référence : itinéraire sans temps, trace réalisée, trace multi-pistes, trace multi-segments, trace avec rupture et trace reconstituée.

**Résultat attendu :** un état fiable des capacités actuelles, sans régression.

### Étape 2 — Sécuriser les données et les opérations GPX

- formaliser la distinction itinéraire/réalisée/reconstituée ;
- définir les règles de conservation des originaux ;
- fiabiliser la fusion des pistes et segments ;
- garantir l'absence de raccordements artificiels ;
- préciser les règles de conservation des horaires, altitudes et métadonnées.

**Résultat attendu :** des transformations GPX prévisibles et réversibles.

### Étape 3 — Faire évoluer la reconstitution

- clarifier le parcours utilisateur de la fonction 6 ;
- identifier la portion manquante ;
- gérer les points de raccordement ;
- produire des horaires estimés identifiables ;
- intégrer la portion sans modifier la trace source ;
- vérifier le résultat dans plusieurs lecteurs GPX.

**Résultat attendu :** un outil de réparation de traces réellement effectuées, avec provenance explicite.

### Étape 4 — Construire les archives optimisées

- définir les niveaux de simplification ;
- comparer les algorithmes candidats ;
- préserver les points essentiels et les ruptures ;
- générer des archives annuelles puis lifetime ;
- mesurer le volume obtenu et la fidélité géographique ;
- conserver la possibilité de régénérer depuis les originaux.

**Résultat attendu :** des archives globales plus légères sans perte de maîtrise des données sources.

### Étape 5 — Mettre en place le catalogue et la cartographie historique

- définir l'index des journées et déplacements ;
- associer chaque entrée à sa source et à sa position dans l'archive ;
- proposer des filtres temporels et par voyage ;
- afficher les informations de chaque déplacement ;
- préserver et documenter la logique de couleurs existante.

**Résultat attendu :** une exploration fluide d'un historique volumineux.

### Étape 6 — Finaliser import et stockage

- raccorder la fonction 7 à une véritable API d'upload ;
- fiabiliser l'authentification et le stockage Dropbox ;
- gérer les erreurs et les reprises ;
- décider du rôle de CloudHub ;
- étudier ensuite l'intégration éventuelle d'autres fournisseurs.

**Résultat attendu :** une centralisation réellement opérationnelle, distincte du prototype actuel.

---

## 14. Tests de non-régression et critères d'acceptation transverses

Chaque évolution importante devrait être validée sur des fichiers de référence et vérifier au minimum :

- le nombre de pistes, segments et points avant/après ;
- la conservation des coordonnées des points qui doivent rester inchangés ;
- la conservation des horodatages réels ;
- l'absence de création d'horodatages présentés comme mesurés ;
- la préservation des altitudes et métadonnées prises en charge ;
- l'absence de liaison entre segments discontinus ;
- la conservation des noms et de l'identité des déplacements ;
- la possibilité de relire le fichier produit dans les outils cibles ;
- la cohérence des distances et durées affichées ;
- l'absence de modification des fichiers originaux.

Les critères précis et les tolérances numériques restent à définir selon les opérations et les formats concernés.

---

## 15. Cartographie fonctionnelle synthétique

```text
HUB GPX — index.html
│
├── Outils de manipulation et d'analyse
│   ├── Fonction 1 : lire / modifier / cartographier
│   ├── Fonction 2 : analyser distance et durée
│   ├── Fonction 3 : contrôler la qualité
│   ├── Fonction 4 : fusionner / simplifier plusieurs GPX
│   ├── Fonction 5 : renommer un lot / produire un ZIP
│   ├── Fonction 6 v1 : planifié → horodaté
│   └── Fonction 6 v2 : planifié → horodaté (variante)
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


CIBLE FONCTIONNELLE
│
├── Manipulation GPX
├── Analyse et contrôle qualité
├── Reconstitution de portions manquantes
├── Fusion structurée et simplification intelligente
├── Archivage annuel / lifetime
├── Catalogue des journées et déplacements
├── Cartographie historique filtrable
└── Import, stockage et synchronisation
```

Les outils 1 à 6 sont des pages autonomes dans les sources examinées : aucun lien direct entre eux n'a été identifié. Les regroupements ci-dessus décrivent des parcours et une organisation cible, pas une orchestration déjà opérationnelle.

---

## 16. Conclusion

HUB GPX ne doit pas être seulement une collection d'outils qui lisent et modifient des fichiers. Il doit devenir un système cohérent de **gestion, de réparation, d'analyse, d'archivage et d'exploration de l'historique des déplacements à vélo**.

La fonction de fusion/simplification est stratégique parce qu'elle doit permettre de constituer un historique annuel ou lifetime, tout en préservant la structure des journées et des déplacements. La reconstitution est tout aussi importante : elle répond à un besoin légitime de réparation d'un historique réel lorsque l'enregistrement GPS a été interrompu, à condition de distinguer clairement les mesures des estimations.

La priorité est de protéger la valeur des données :
- conserver les originaux ;
- maintenir la chronologie réelle ;
- distinguer les mesures GPS des reconstitutions ;
- préserver les pistes, segments et discontinuités ;
- ne jamais inventer de continuité géographique ;
- pouvoir retrouver chaque déplacement dans une archive globale.

Les archives simplifiées, le catalogue et la cartographie doivent ensuite permettre de parcourir facilement cet historique, même lorsqu'il devient très volumineux.

**Priorités immédiates :**
1. stabiliser les liens et documenter les versions actuelles ;
2. comparer les deux versions de la fonction 6 ;
3. valider les règles de fusion de la fonction 4 ;
4. formaliser la provenance des points et horaires reconstitués ;
5. définir les règles d'archivage annuel/lifetime et de simplification ;
6. concevoir le catalogue et la cartographie historique ;
7. terminer ensuite la chaîne d'import et de stockage.

---

## 17. Historique et limites de cette consolidation

Ce document fusionne deux sources de travail :
- **Analyse fonctionnelle et cartographie du projet** : inventaire détaillé des pages HTML, correspondances de noms, menu, backend, routes API, dépendances, parcours et état de maturité.
- **Synthèse fonctionnelle et améliorations recherchées** : vocabulaire métier, distinction itinéraire/réalisée/reconstituée, exemple de réparation d'une portion manquante, exigences de fusion, simplification, archivage et cartographie historique.

Lorsque les deux sources différaient dans leur niveau de certitude, les informations ont été conservées avec une qualification explicite plutôt que transformées en certitudes. En particulier :
- l'export de la fonction 4 est signalé comme à recontrôler dans l'interface actuelle ;
- la fonction 5 est décrite comme un renommage et un regroupement ZIP, sans lui attribuer une fusion GPX non démontrée ;
- les deux variantes de la fonction 6 sont maintenues ;
- les fonctions 7 à 10 sont conservées dans l'inventaire, même si la synthèse des améliorations se concentrait principalement sur les outils GPX ;
- les archives annuelles/lifetime, le catalogue et la cartographie historique sont présentés comme des objectifs, pas comme des fonctions dont l'implémentation complète serait démontrée.

Une nouvelle révision devra être effectuée après inspection de la version actuelle du dépôt et tests des pages réellement utilisées.
