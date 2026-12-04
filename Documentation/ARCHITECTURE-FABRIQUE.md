Voici une synthèse structurée qui reprend l'organisation de la Fabrique ArJuPiLeDa, l'état d'avancement des projets et, surtout, la stratégie à adopter pour gérer plusieurs dépôts Git indépendants.

L'objectif est de disposer d'un document de référence pour poursuivre le travail sans perdre les décisions prises ni risquer de perturber les projets existants.

# FABRIQUE ARJUPILEDA PROJECTS

## Synthèse de l'organisation et stratégie de gestion des projets

**Version :** 1.0\
**Date :** 25 novembre 2026\
**Statut :** Organisation en cours de mise en place

---

# Chapitre 1 – Présentation générale

La Fabrique ArJuPiLeDa est un espace de travail destiné à accueillir plusieurs projets informatiques indépendants.

L'objectif est de pouvoir développer, tester, faire évoluer et maintenir plusieurs applications sans mélanger leurs fichiers, leurs dépendances ou leurs historiques de développement.

Les projets doivent pouvoir évoluer séparément, tout en partageant éventuellement des outils et des composants communs.

Les principes retenus sont :

- Une racine de travail commune.
- Un répertoire indépendant pour chaque projet.
- Un dépôt Git indépendant pour chaque projet.
- Un espace spécifique pour les outils partagés.
- Une documentation générale à la racine.
- Une organisation permettant d'ajouter facilement de nouveaux projets.

# Chapitre 2 – Organisation des répertoires

## 2.1. Structure générale

La structure cible est la suivante :

```
FABRIQUE-ARJUPILEDA-PROJECTS/
│
├── README.md
├── arborescence.txt
│
├── HUB-GPX-PROJECT/
│   ├── .git/
│   ├── .gitignore
│   ├── Cahier_des_charges_HUB_GPX_V2.html
│   ├── gpx_uploader.html
│   ├── gpx_uploader_parametrage.html
│   ├── scripts .bat et .ps1
│   └── backend/
│       ├── main.py
│       ├── requirements.txt
│       └── ...
│
├── CLOUDHUB-DISQUE-VIRTUEL-PROJECT/
│   ├── .git/
│   └── futurs fichiers CloudHub
│
├── SHARED-TOOLS/
│   └── outils et composants communs
│
└── PROJET3/
    └── futur projet
```

Cette représentation décrit la structure souhaitée. La présence effective des dossiers `.git` reste à vérifier.

## 2.2. Rôle des répertoires

| Répertoire                      | Fonction                                       |
| ------------------------------- | ---------------------------------------------- |
| FABRIQUE-ARJUPILEDA-PROJECTS    | Racine de travail commune                      |
| HUB-GPX-PROJECT                 | Application de gestion des traces GPX          |
| CLOUDHUB-DISQUE-VIRTUEL-PROJECT | Application de stockage et de fédération cloud |
| SHARED-TOOLS                    | Outils réutilisables                           |
| PROJET3                         | Emplacement réservé à un futur projet          |
| README.md                       | Documentation générale                         |

# Chapitre 3 – Présentation des projets

## 3.1. HUB-GPX-PROJECT

Projet consacré à la gestion centralisée des fichiers GPX.

Objectifs principaux :

- Récupérer les traces réalisées depuis différentes applications.
- Stocker et sauvegarder les fichiers GPX.
- Organiser les parcours planifiés et les parcours réalisés.
- Détecter les doublons.
- Gérer les versions et les variantes.
- Faciliter les échanges avec Garmin, Strava, Komoot et Geovelo.
- Conserver la maîtrise des données personnelles.

Le projet dispose déjà d'une première interface HTML et d'un backend Python.

Fichiers identifiés :

- `gpx_uploader.html`
- `gpx_uploader_parametrage.html`
- `Cahier_des_charges_HUB_GPX_V2.html`
- `backend/main.py`
- `backend/requirements.txt`

## 3.2. CLOUDHUB-DISQUE-VIRTUEL-PROJECT

Projet consacré à la création d'un disque virtuel fédérant plusieurs espaces de stockage cloud.

L'ambition est de proposer une interface unifiée permettant de travailler avec différents fournisseurs de stockage.

Le projet doit être indépendant de HUB-GPX, même si les deux applications pourront éventuellement communiquer.

Le fichier `cloudhub_disque_virtuel.html` se trouve encore dans HUB-GPX-PROJECT dans la dernière structure décrite.

Il faudra donc le transférer vers son nouveau projet, après vérification de Git.

## 3.3. SHARED-TOOLS

Espace destiné à accueillir les outils communs :

- Scripts utilitaires.
- Composants JavaScript réutilisables.
- Fonctions communes.
- Documentation technique.
- Outils de développement.

Attention : un dossier commun ne signifie pas que les projets doivent partager un dépôt Git. Les dépendances communes pourront être intégrées ou référencées séparément.

# Chapitre 4 – Stratégie Git : un dépôt indépendant par projet

## 4.1. Principe fondamental

La décision recommandée est de ne pas créer un dépôt Git unique à la racine de FABRIQUE-ARJUPILEDA-PROJECTS.

Chaque projet possède son propre dépôt Git.

Concrètement :

```
FABRIQUE-ARJUPILEDA-PROJECTS/
│
├── HUB-GPX-PROJECT/
│   └── .git/
│
├── CLOUDHUB-DISQUE-VIRTUEL-PROJECT/
│   └── .git/
│
└── PROJET3/
    └── .git/
```

La racine commune n'est qu'un répertoire de travail. Elle n'a pas besoin de posséder son propre `.git`.

## 4.2. Pourquoi cette organisation ?

Elle présente plusieurs avantages.

**Indépendance des développements**

Une modification dans CloudHub ne modifie pas l'historique de HUB-GPX.

**Historique distinct**

Chaque projet possède ses propres commits, branches, tags et versions.

**Publication indépendante**

Chaque projet peut être publié sur son propre dépôt GitHub.

**Maintenance simplifiée**

Les dépendances, les fichiers de configuration et les versions évoluent séparément.

**Évolutivité**

Un nouveau projet peut être ajouté sans modifier les dépôts existants.

## 4.3. Ce qu'il faut éviter

Il faut éviter cette organisation :

```
FABRIQUE-ARJUPILEDA-PROJECTS/
│
├── .git/
│
├── HUB-GPX-PROJECT/
│
└── CLOUDHUB-DISQUE-VIRTUEL-PROJECT/
```

Dans ce cas, les deux applications appartiennent au même dépôt Git.

On pourrait techniquement gérer plusieurs projets dans ce dépôt, mais cela ne correspond pas à l'architecture souhaitée.

Il faut également éviter de placer un dépôt Git dans un autre dépôt Git, sauf utilisation volontaire et maîtrisée des sous-modules.

# Chapitre 5 – Mise en place et vérification de Git

Les manipulations doivent être effectuées progressivement, sans supprimer de fichiers ni réinitialiser un dépôt existant.

## 5.1. Se placer à la racine

Dans PowerShell :

```
cd "C:\Users\6712330L\OneDrive - SNCF\PAR\FABRIQUE-ARJUPILEDA-PROJECTS"
```

## 5.2. Vérifier les dossiers cachés

```
Get-ChildItem -Force
```

Cette commande permet notamment de rechercher les dossiers `.git`.

## 5.3. Vérifier la racine Git de HUB-GPX

```
git -C ".\HUB-GPX-PROJECT" rev-parse --show-toplevel
```

Trois situations sont possibles :

**Situation A :** la commande retourne le chemin de `HUB-GPX-PROJECT`.

C'est le résultat attendu : HUB-GPX dispose de son propre dépôt.

**Situation B :** la commande retourne le chemin de `FABRIQUE-ARJUPILEDA-PROJECTS`.

Cela signifie que HUB-GPX appartient actuellement à un dépôt Git situé à la racine. Il faudra étudier une séparation du dépôt avant toute modification.

**Situation C :** Git indique que le répertoire n'est pas un dépôt.

Il faudra déterminer si le dépôt a été déplacé ou si Git n'a jamais été initialisé.

## 5.4. Vérifier l'état du dépôt HUB-GPX

```
git -C ".\HUB-GPX-PROJECT" status
```

Puis :

```
git -C ".\HUB-GPX-PROJECT" remote -v
```

Ces commandes permettent de connaître :

- L'état des fichiers.
- Les modifications non enregistrées.
- Les dépôts distants associés.
- L'éventuelle publication sur GitHub.

**Règle de sécurité : ne jamais supprimer le dossier `.git` pour tenter de corriger une organisation.**

# Chapitre 6 – Création du dépôt indépendant CloudHub

Une fois le contenu CloudHub transféré dans son répertoire définitif, il pourra être initialisé indépendamment.

## 6.1. Transfert du fichier existant

Depuis la racine :

```
Copy-Item `
  ".\HUB-GPX-PROJECT\cloudhub_disque_virtuel.html" `
  ".\CLOUDHUB-DISQUE-VIRTUEL-PROJECT\"
```

Je recommande une copie dans un premier temps plutôt qu'un déplacement direct.

On pourra vérifier le nouveau fichier avant de supprimer l'ancien.

## 6.2. Initialisation de Git

Uniquement si CloudHub ne possède pas déjà de dépôt :

```
git -C ".\CLOUDHUB-DISQUE-VIRTUEL-PROJECT" init
```

Puis :

```
git -C ".\CLOUDHUB-DISQUE-VIRTUEL-PROJECT" status
```

## 6.3. Premier commit

Après vérification des fichiers :

```
git -C ".\CLOUDHUB-DISQUE-VIRTUEL-PROJECT" add .
```

```
git -C ".\CLOUDHUB-DISQUE-VIRTUEL-PROJECT" commit -m "Initialisation du projet CloudHub"
```

Le dépôt CloudHub dispose alors de son propre historique.

La création d'un dépôt distant GitHub pourra être réalisée ultérieurement.

# Chapitre 7 – Gestion des dépôts GitHub

À terme, chaque projet pourra posséder son dépôt distant :

| Projet   | Dépôt local | Dépôt distant       |
| -------- | ----------- | ------------------- |
| HUB-GPX  | Indépendant | HUB-GPX sur GitHub  |
| CloudHub | Indépendant | CloudHub sur GitHub |
| Projet 3 | Indépendant | Projet 3 sur GitHub |

Les commandes de publication seront exécutées depuis chaque projet.

Exemple pour CloudHub, une fois le dépôt GitHub créé :

```
git remote add origin ADRESSE_DU_DEPOT_GITHUB
git branch -M main
git push -u origin main
```

Il ne faut pas inventer ou réutiliser l'adresse d'un dépôt existant : chaque projet doit être associé au bon dépôt distant.

# Chapitre 8 – Utilisation de VS Code

La racine `FABRIQUE-ARJUPILEDA-PROJECTS` pourra être ouverte dans VS Code comme espace de travail global.

Cela permettra :

- D'accéder à tous les projets.
- De rechercher des fichiers dans toute la Fabrique.
- De travailler sur plusieurs applications.
- De centraliser la documentation.

Cependant, les opérations Git doivent être effectuées dans le dépôt correspondant au projet concerné.

Exemple :

```
git -C ".\HUB-GPX-PROJECT" status
```

ou :

```
git -C ".\CLOUDHUB-DISQUE-VIRTUEL-PROJECT" status
```

Il faudra vérifier le dépôt sélectionné dans l'interface Source Control de VS Code avant chaque commit.

# Chapitre 9 – Règles d'organisation à conserver

1. La racine FABRIQUE-ARJUPILEDA-PROJECTS ne contient pas de dépôt Git global.
2. Chaque application possède son propre dépôt Git.
3. Aucun projet ne doit être placé à l'intérieur d'un autre projet.
4. Les fichiers propres à une application restent dans son répertoire.
5. Les outils communs sont placés dans SHARED-TOOLS.
6. Les projets peuvent avoir des dépôts GitHub distincts.
7. Toute opération de déplacement est précédée d'une vérification Git.
8. Les sauvegardes cloud ne remplacent pas les commits Git.
9. Les fichiers sensibles et secrets ne doivent jamais être publiés dans Git.
10. La documentation générale reste à la racine.

# Chapitre 10 – Plan d'action

| Étape | Action                                       | Statut                         |
| ----- | -------------------------------------------- | ------------------------------ |
| 1     | Créer la racine FABRIQUE-ARJUPILEDA-PROJECTS | Réalisé                        |
| 2     | Séparer HUB-GPX et CloudHub en répertoires   | Réalisé au niveau des dossiers |
| 3     | Créer README.md général                      | Réalisé                        |
| 4     | Créer SHARED-TOOLS                           | Réalisé                        |
| 5     | Vérifier le dépôt Git de HUB-GPX             | À faire                        |
| 6     | Vérifier l'existence d'un Git à la racine    | À faire                        |
| 7     | Transférer cloudhub_disque_virtuel.html      | À faire                        |
| 8     | Initialiser le dépôt CloudHub indépendant    | À faire                        |
| 9     | Vérifier les dépôts distants GitHub          | À faire                        |
| 10    | Finaliser l'espace de travail VS Code        | À faire                        |

---

## Conclusion

La Fabrique ArJuPiLeDa doit être considérée comme un environnement de développement regroupant plusieurs applications autonomes.

Le choix d'un dépôt Git indépendant par projet est le plus adapté à cette organisation.

Il permet de conserver la liberté de développement, de publication et de maintenance de chaque application, sans créer de dépendance artificielle entre HUB-GPX et CloudHub.

**La prochaine opération prioritaire est la vérification de la racine réelle du dépôt Git de HUB-GPX.**

Aucune suppression ou migration de dépôt ne doit être entreprise avant cette vérification.

## **Première étape concrète**

Je te propose de ne faire aucune modification pour le moment et de commencer par ce diagnostic.

Copie-colle ces commandes dans PowerShell, depuis la racine de la Fabrique :

```
Write-Host "`n=== RACINE ==="
Get-Location
Get-ChildItem -Force

Write-Host "`n=== DEPOT HUB-GPX ==="
git -C ".\HUB-GPX-PROJECT" rev-parse --show-toplevel

Write-Host "`n=== ETAT HUB-GPX ==="
git -C ".\HUB-GPX-PROJECT" status

Write-Host "`n=== DEPOTS DISTANTS ==="
git -C ".\HUB-GPX-PROJECT" remote -v

Write-Host "`n=== DEPOT CLOUDHUB ==="
git -C ".\CLOUDHUB-DISQUE-VIRTUEL-PROJECT" rev-parse --show-toplevel
```

Transmets-moi le résultat.

Nous pourrons alors procéder à la réorganisation en toute sécurité, en conservant l'historique Git existant et sans perdre les développements déjà réalisés.

**Ma recommandation :** faire de cette synthèse le document de référence `ARCHITECTURE-FABRIQUE.md`, placé à la racine de `FABRIQUE-ARJUPILEDA-PROJECTS`.