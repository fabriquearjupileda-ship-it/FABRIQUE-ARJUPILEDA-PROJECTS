# HUB GPX --- Synthèse fonctionnelle et améliorations recherchées

**Document de travail --- décembre 2026**

## 1. Objet du projet

Le projet **Projet09-HubGpx**, historiquement constitué de plusieurs
pages HTML indépendantes, vise à réunir des outils de manipulation,
d'analyse, de transformation, d'archivage et de visualisation des traces
vélo au format GPX.

L'ambition est de faire évoluer ce « couteau suisse GPX » vers un
véritable HUB cohérent, capable de travailler sur les fichiers GPX, de
préserver l'historique des déplacements et de visualiser l'ensemble des
parcours effectués au fil du temps.

La démarche retenue est progressive : inventorier les fonctions
existantes, comprendre leur comportement réel, identifier les
améliorations souhaitées, puis seulement définir l'architecture cible.
Il ne faut pas supprimer ou fusionner prématurément des fonctions sans
avoir vérifié leurs capacités et leurs éventuelles spécificités.

## 2. Vocabulaire et nature des données

Une distinction fondamentale doit structurer le HUB.

### 2.1 Itinéraire --- projet

Un **itinéraire** représente un parcours prévu ou planifié. Il contient
principalement une succession ordonnée de coordonnées géographiques. Il
peut également comporter des altitudes ou des métadonnées.

Les horodatages de passage sont généralement absents : l'itinéraire
décrit où passer, mais pas à quelle heure le cycliste y est
effectivement passé.

### 2.2 Trace GPS réalisée

Une **trace GPS réalisée** correspond à un déplacement enregistré par un
appareil GPS, par exemple un compteur Garmin.

Elle contient des coordonnées et, généralement, un horodatage pour
chaque point enregistré. Ces données permettent notamment de calculer
les heures de passage, les intervalles entre points, la durée et les
vitesses.

### 2.3 Trace reconstituée

Une **trace reconstituée** correspond à un parcours réellement effectué,
mais dont une partie de l'enregistrement GPS a été perdue ou
interrompue.

Exemple : lors d'un voyage à vélo de Dieppe à Caen en trois jours
(Dieppe -- Étretat -- Le Havre -- Deauville -- Caen), une panne de
batterie du compteur a empêché l'enregistrement des vingt derniers
kilomètres. L'objectif est de reconstituer la portion manquante à partir
de l'itinéraire correspondant, d'une date, d'une heure de départ et
d'une vitesse moyenne estimée, puis de l'ajouter au reste du parcours.

Il ne s'agit donc pas de fabriquer un parcours fictif, mais de réparer
ou compléter l'historique d'un déplacement effectivement réalisé.

Les données doivent garder une provenance identifiable : - points
mesurés et horodatages enregistrés par le GPS ; - points reconstitués et
horaires estimés.

### 2.4 Attention à la classification automatique

La présence d'horodatages est un indice structurel, mais ne prouve pas à
elle seule qu'une trace a été enregistrée par un GPS. Un itinéraire peut
avoir reçu des horaires calculés.

Le HUB devrait donc distinguer, autant que possible, la nature du
parcours et la provenance des données temporelles. Les catégories «
itinéraire », « réalisée » et « reconstituée » sont plus utiles qu'une
classification fondée uniquement sur la présence ou l'absence de balises
`<time>`.

## 3. Inventaire des fonctions examinées

Les descriptions ci-dessous reprennent les éléments observés dans les
interfaces et les résultats communiqués. Lorsqu'un comportement du code
n'a pas été vérifié, il est signalé comme restant à confirmer.

### Fonction 1 --- `fonction1-gpx-tools.html`

**Rôle : manipulation individuelle d'un fichier GPX.**

Fonctionnalités identifiées : - ouverture d'un fichier `.gpx` ; -
affichage du nom de la trace, du nombre de points, de la distance, de la
durée et des coordonnées de départ et d'arrivée ; - inversion du sens de
la trace ; - réinitialisation ; - définition d'une nouvelle date et
heure de départ ; - recalcul des horodatages des points en conservant
les intervalles entre points ; - affichage cartographique avec Leaflet /
OpenStreetMap ; - export local du GPX modifié, sans envoi au serveur.

Cette fonction est un outil autonome de manipulation. Elle peut être
utile pour des itinéraires sans horaires comme pour des traces
horodatées, à condition de distinguer les opérations applicables à
chaque nature de fichier.

### Fonction 2 --- `fonction2-GPXduree-distance.html`

**Rôle : analyse simple des distances et des temps entre points.**

L'interface porte le titre « Analyse d'un fichier GPX Multi-Pistes ».
Elle permet de charger un fichier et de lancer une analyse.

Résultats constatés sur un exemple : - 897 points ; - distance moyenne
entre points : 20,2 m ; - durée moyenne entre points : 3,6 s.

Les valeurs initialement égales à zéro avant le chargement du fichier
correspondent à l'état initial de l'interface ; elles ne permettent pas
de conclure que la fonction est défectueuse.

La fonction 2 semble être une analyse rapide. Elle pourrait
éventuellement être intégrée à la fonction 3 à terme, mais il faudrait
conserver un accès simple aux indicateurs essentiels.

### Fonction 3 --- `fonction3-QualiteGPX.html`

**Rôle : analyse détaillée de la qualité d'un GPX.**

L'interface affiche : - nombre de pistes ; - nombre total de points ; -
distance totale ; - distance moyenne, minimale et maximale entre points
; - temps moyen, minimal et maximal entre points ; - anomalies
détectées.

Deux exemples ont été examinés :

  Indicateur              Itinéraire Dieppe--Rouen   Retour vélotaf
  --------------------- -------------------------- ----------------
  Nombre de pistes                               1                1
  Nombre de points                           6 303              897
  Distance totale                        236,63 km         18,13 km
  Distance moyenne                         37,55 m          20,24 m
  Distance minimale                         0,31 m           0,13 m
  Distance maximale                     1 107,59 m         289,25 m
  Temps moyen                               0,00 s           3,64 s
  Temps minimal                             0,00 s           0,02 s
  Temps maximal                             0,00 s          52,07 s
  Anomalies affichées                       Aucune           Aucune

Le premier fichier est structurellement un itinéraire sans horodatages ;
les temps à zéro indiquent donc que les données temporelles sont
absentes, et non que le trajet aurait duré zéro seconde.

Le second fichier possède des horodatages sur tous ses points. Sa durée
entre le premier et le dernier point est d'environ 54 min 23,54 s.

La fonction 3 apparaît comme une version plus élaborée de la fonction 2.
Une évolution importante serait d'adapter les contrôles à la nature du
fichier : une longue distance entre deux points peut être suspecte, mais
peut aussi être normale sur un itinéraire peu détaillé. De même, un
intervalle temporel important n'est pas nécessairement une anomalie dans
une trace réalisée.

### Fonction 4 --- `fonction4-GenereGPXmultiTracks.html`

**Rôle constaté : fusion de plusieurs fichiers GPX et simplification par
réduction du nombre de points.**

L'interface présente : - choix de plusieurs fichiers GPX ; - facteur de
simplification : 1/1 (tous les points), 1/2, 1/3 ou 1/5 ; - commande «
Fusionner et Simplifier » ; - affichage du code GPX résultant dans une
fenêtre.

Aucun bouton d'export n'a été constaté dans l'interface observée. Il
reste à vérifier si un téléchargement apparaît après génération ou si le
code XML doit être copié manuellement.

Un point technique majeur reste à vérifier dans le comportement actuel :
la fusion peut conserver plusieurs pistes indépendantes, regrouper
plusieurs segments dans une piste, ou concaténer les points. Ces
opérations n'ont pas les mêmes conséquences.

#### Importance stratégique de cette fonction

Cette fonction est appelée à devenir un pilier du HUB. L'objectif à
terme est de pouvoir constituer : - un GPX annuel ; - voire un GPX «
lifetime » regroupant toutes les traces réalisées.

La fusion doit préserver la structure et l'identité des déplacements,
leurs dates, leurs horaires et leurs discontinuités. Elle ne doit jamais
relier artificiellement deux portions de parcours.

### Fonction 5 --- `fonction5-AnalyseGPX2.html`

**Rôle identifié à partir de l'interface : renommage et regroupement de
fichiers GPX.**

Éléments visibles : - « Renommer des fichiers GPX » ; - « Générer ZIP ».

Il faut distinguer le regroupement de plusieurs fichiers dans une
archive ZIP de la fusion de leurs contenus dans un fichier GPX unique.
Le comportement précis de la fonction reste à confirmer : l'archive peut
contenir plusieurs fichiers GPX renommés, mais rien dans les éléments
observés ne prouve qu'elle crée un GPX fusionné.

Cette fonction pourrait contribuer à la préparation et à l'organisation
des archives originales.

### Fonction 6 --- `fonction6-GPXplanifie-vers-GPXrealise1.html`

**Rôle réel : reconstitution d'une portion de trace GPS manquante.**

L'interface demande : - un GPX planifié ; - une date de départ ; - une
heure de départ ; - une vitesse moyenne en km/h.

Elle génère un GPX avec un horodatage attribué à chaque point.

Son usage spécifique est de compléter une trace d'un déplacement
réellement effectué lorsque l'enregistrement GPS a été interrompu, par
exemple à cause d'une panne de batterie.

La vitesse moyenne sert à estimer les horaires des points de la portion
reconstituée. Ces horaires ne doivent pas être confondus avec des
horaires réellement enregistrés par le compteur.

Amélioration souhaitable : permettre d'intégrer proprement la portion
reconstruite à la trace originale, en conservant la provenance des
points et en évitant les doublons ou les liaisons artificielles.

## 4. Fusion : préserver les journées, les pistes et les discontinuités

La fusion est un sujet central du futur HUB. Il faut distinguer
plusieurs structures possibles.

### 4.1 Un fichier GPX contenant plusieurs pistes

Un même fichier peut contenir plusieurs pistes (`trk`). Chaque piste
conserve son identité, son nom éventuel, ses points et ses horaires.

C'est une structure adaptée à l'archivage annuel ou lifetime : un
fichier physique commun, mais des déplacements qui restent séparés.

### 4.2 Une piste contenant plusieurs segments

Une piste (`trk`) peut contenir plusieurs segments (`trkseg`). Cela
permet de représenter des portions discontinues appartenant à une même
activité ou journée.

Exemple : - vélo de A vers B ; - trajet en train de B vers C, non
enregistré à vélo ; - reprise du vélo de C vers D.

La représentation peut contenir un premier segment A--B et un second
segment C--D, avec leurs horaires respectifs. Aucun segment GPS ne doit
relier B à C.

### 4.3 Plusieurs pistes pour plusieurs déplacements d'une journée

Une autre représentation possible consiste à conserver deux pistes
distinctes dans la même journée : une piste A--B et une piste C--D.

Pour l'archivage, cette solution peut mieux préserver l'identité de
chaque déplacement. Le choix entre plusieurs pistes et plusieurs
segments doit être explicite dans le HUB et validé par des tests de
compatibilité avec les logiciels de visualisation utilisés.

### 4.4 Règles impératives de fusion

-   Conserver les dates et les horodatages d'origine.
-   Ne pas recalculer les heures des traces réellement enregistrées.
-   Ne pas créer de liaison géographique fictive entre des portions
    discontinues.
-   Préserver les noms et l'identité des pistes et des segments.
-   Ne pas mélanger les points de journées différentes.
-   Conserver les altitudes et autres informations disponibles lorsque
    cela est possible.
-   Pouvoir retrouver chaque journée et chaque déplacement à l'intérieur
    du fichier global.

## 5. Simplification intelligente des traces

La réduction actuelle par prélèvement régulier (un point sur deux, trois
ou cinq) est simple, mais elle peut supprimer des points importants,
notamment dans les virages.

Le besoin est de réduire fortement le volume des archives tout en
conservant une représentation géographique pertinente.

### 5.1 Quatre niveaux de représentation envisagés

  -----------------------------------------------------------------------
  Niveau                  Nom proposé             Objectif
  ----------------------- ----------------------- -----------------------
  0                       Original                Conserver tous les
                                                  points de
                                                  l'enregistrement GPS

  1                       Fidèle                  Réduction légère,
                                                  parcours très proche de
                                                  l'original

  2                       Synthétique             Conserver les grandes
                                                  courbes et changements
                                                  de direction

  3                       Schématique             Représentation très
                                                  simplifiée,
                                                  éventuellement un
                                                  segment départ-arrivée
  -----------------------------------------------------------------------

Ces niveaux sont des propositions de travail, pas encore une
spécification définitive.

### 5.2 Adapter la densité à la géométrie

Le nombre de points conservés doit dépendre de la complexité du parcours
: - forte réduction sur une longue ligne droite ; - davantage de points
dans les virages et les portions sinueuses ; - conservation des
changements importants de direction ; - conservation des points de
départ et d'arrivée ; - attention particulière aux intersections ou
changements de route significatifs.

Une méthode telle que Douglas-Peucker constitue un candidat pour la
simplification géométrique. Visvalingam-Whyatt peut également être
étudiée. Une simplification adaptative pourrait faire varier la
tolérance selon le niveau de détail souhaité et la complexité locale.

Si l'objectif est de coller exactement au réseau routier, la
simplification géométrique ne suffit pas nécessairement : un
rapprochement avec un réseau routier cartographique serait un chantier
distinct.

### 5.3 Distinguer fidélité géographique et fidélité temporelle

La simplification géographique et la conservation des données
temporelles sont deux sujets différents.

Pour les points conservés : - garder leurs coordonnées d'origine ; -
garder leurs horodatages d'origine lorsqu'ils existent ; - ne pas
inventer d'horaires intermédiaires ; - préserver le départ et l'arrivée.

Les indicateurs réels du trajet (distance mesurée, durée réelle, heures
de départ et d'arrivée) doivent être conservés séparément de ceux
recalculés sur la géométrie simplifiée. La distance d'une polyligne
simplifiée peut être différente de la distance réellement parcourue.

### 5.4 Ne jamais altérer les originaux

Les fichiers GPX originaux doivent rester intacts. Les archives
optimisées doivent pouvoir être régénérées à partir des originaux si les
algorithmes ou les paramètres de simplification évoluent.

Une organisation en trois niveaux est envisagée : 1. **Originaux** :
archives sources complètes et intouchables. 2. **Archives optimisées** :
versions annuelles ou lifetime simplifiées. 3. **Fichiers de travail** :
extraits ou copies temporaires utilisés pour les manipulations et
analyses.

## 6. Visualisation cartographique de l'historique

Les premières versions du projet permettaient déjà d'afficher de
nombreuses traces vélo sur une carte couvrant une grande partie de
l'Europe.

La capture communiquée montre des parcours représentés par couleurs.
L'utilisateur précise que chaque journée, ou chaque trace à l'intérieur
d'une journée, apparaît sous deux couleurs. La signification exacte de
cette bichromie reste à documenter.

L'objectif est de préserver et faire évoluer cette visualisation : -
afficher toutes les traces d'un historique annuel ou lifetime sur une
carte unique ; - distinguer visuellement les journées et les
déplacements ; - filtrer par année, mois, voyage ou journée ; -
sélectionner une trace et retrouver ses informations ; - afficher
notamment son nom, sa date, sa distance, sa durée et ses heures de
départ et d'arrivée ; - zoomer automatiquement sur une trace
sélectionnée ; - masquer ou réafficher certaines traces.

Les couleurs ne sont pas nécessairement définies par le standard GPX de
base. Elles peuvent relever du logiciel d'affichage ou d'extensions. Il
faudra donc vérifier comment les premières versions attribuent les deux
couleurs et préserver cette logique si elle est utile.

Une distinction d'architecture est souhaitable entre : - le fichier GPX
d'archive, qui conserve les données ; - le catalogue ou index des
trajets, qui facilite les recherches et filtres ; - la visualisation
cartographique, qui affiche les traces sélectionnées.

## 7. Organisation fonctionnelle cible envisagée

Le regroupement des fonctions existantes pourrait progressivement
conduire à une architecture modulaire :

### Couteau suisse GPX

Outil central de manipulation : - charger et examiner un GPX ; -
inverser une trace ; - modifier ou corriger les données temporelles ; -
fusionner des fichiers ; - préserver ou organiser les pistes et segments
; - découper et assembler des portions ; - simplifier une trace ; -
exporter le résultat.

### Analyse GPX

-   statistiques de distance et de durée ;
-   distances et temps entre points ;
-   contrôles de qualité ;
-   détection d'anomalies ;
-   analyses adaptées aux itinéraires, traces réalisées et traces
    reconstituées.

La fonction 2 pourrait éventuellement être intégrée à la fonction 3, en
conservant une analyse rapide.

### Reconstitution de traces

-   compléter une trace interrompue ;
-   utiliser un itinéraire pour reconstruire une portion manquante ;
-   attribuer des horaires estimés ;
-   distinguer clairement les données mesurées des données
    reconstituées.

### Gestion et archivage GPX

-   organiser les fichiers originaux ;
-   renommer et regrouper les fichiers ;
-   générer des archives ZIP ;
-   construire des GPX annuels et lifetime ;
-   conserver un index des journées et déplacements.

### Exploration cartographique

-   afficher l'historique global ;
-   filtrer et sélectionner les trajets ;
-   préserver la distinction visuelle des journées et des traces.

Le projet historique comprend également des fonctions d'upload, de
paramétrage, de stockage cloud/Dropbox, de disque virtuel et de
documentation (fonctions 7 à 10 dans la numérotation initiale). Leur
inventaire détaillé et leur intégration devront être poursuivis
séparément.

## 8. Exigences structurantes à retenir

Les principes suivants devraient guider les évolutions du HUB :

1.  **Ne jamais perdre les originaux.**
2.  **Préserver les dates et heures réelles des traces enregistrées.**
3.  **Identifier les données reconstituées et leurs horaires estimés.**
4.  **Distinguer itinéraire, trace réalisée et trace reconstituée.**
5.  **Préserver les journées, pistes et segments lors des fusions.**
6.  **Ne jamais créer de liaison GPS fictive entre deux portions
    discontinues.**
7.  **Simplifier selon la géométrie, et non par simple prélèvement
    uniforme.**
8.  **Séparer la fidélité géographique de la fidélité temporelle.**
9.  **Pouvoir produire des archives annuelles et lifetime de volume
    maîtrisé.**
10. **Conserver une visualisation cartographique de l'ensemble de
    l'historique.**
11. **Permettre de retrouver chaque déplacement à l'intérieur d'une
    archive globale.**
12. **Faire évoluer le projet sans régression et sans supprimer les
    outils historiques avant validation de leurs remplaçants.**

## 9. Points restant à vérifier ou à décider

-   Le comportement exact de la fonction 4 : pistes conservées, segments
    créés ou concaténation des points.
-   La présence ou l'absence d'un véritable export dans la fonction 4.
-   Le contenu exact du ZIP généré par la fonction 5.
-   Le comportement de la fonction 6 lors de l'intégration d'une portion
    reconstruite à une trace existante.
-   Le choix entre plusieurs pistes ou plusieurs segments pour
    représenter plusieurs déplacements d'une même journée.
-   La signification des deux couleurs utilisées dans la cartographie
    historique.
-   Les algorithmes, tolérances et niveaux définitifs de simplification.
-   Le format et le contenu du catalogue permettant de retrouver les
    trajets dans les archives annuelles ou lifetime.
-   Les fonctionnalités exactes des fonctions 7 à 10 et les dépendances
    avec le backend et le stockage cloud.

## 10. Conclusion

Le HUB GPX ne doit pas être seulement une collection d'outils qui lisent
et modifient des fichiers. Il doit devenir un système cohérent de
**gestion, de réparation, d'analyse, d'archivage et d'exploration de
l'historique des déplacements à vélo**.

La fonction de fusion/simplification est stratégique parce qu'elle doit
permettre de constituer un historique annuel ou lifetime, tout en
préservant la structure des journées et des déplacements.

La priorité est de protéger la valeur des données : conserver les
originaux, maintenir la chronologie, distinguer les mesures GPS des
reconstitutions et ne jamais inventer de continuité géographique. Les
archives simplifiées et la cartographie doivent ensuite permettre de
parcourir facilement cet historique, même lorsqu'il devient très
volumineux.
