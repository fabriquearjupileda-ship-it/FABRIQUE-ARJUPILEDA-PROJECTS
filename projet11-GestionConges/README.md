# Gestion des congés — version multi-années

Application web locale de gestion des congés avec calendrier annuel, tableau consolidé des droits et soldes, import/export Excel multi-années et export iCalendar.

## Démarrage

1. Décompresser l'archive.
2. Ouvrir un terminal dans le dossier du projet.
3. Lancer `python -m http.server 8000`.
4. Ouvrir `http://localhost:8000`.

Ne pas ouvrir `index.html` directement en `file://` : les modules JavaScript nécessitent un serveur HTTP. ExcelJS est chargé depuis jsDelivr ; une connexion Internet est donc nécessaire pour l'import/export Excel.

## Format Excel pris en charge

Une même feuille contient des blocs annuels. Le format est :

- Droits : colonne A = `Droits`, B = année, C = code (`CA`, `RQ`, `VT`), D = valeur.
- En-tête calendrier : A = `Information`, B = `Année`, C = `Mois`, D à AH = jours 1 à 31.
- Calendrier : A = `Calendrier`, B = année, C = numéro du mois, D à AH = codes des jours 1 à 31.

L'import lit tous les blocs dont l'année est supérieure ou égale à 2025. L'année 2024 et les années antérieures sont volontairement ignorées, y compris à l'export : elles restent inchangées dans le classeur source.

Les codes reconnus sont CA, RQ, VT, WE, F et NV. Les cellules hors mois ne sont pas interprétées comme des dates.

## Multi-années

Chaque année possède son propre calendrier et ses propres droits. Le sélecteur d'année affiche une année déjà importée ou crée une année vide si elle n'existe pas. Les droits non renseignés ne sont pas remplacés par des valeurs fictives. Lors de l'export, les années présentes dans l'état de l'application sont réécrites dans le même classeur ; les années antérieures à 2025 ne sont pas touchées.

L'export met à jour les lignes de calendrier et de droits existantes. Pour une nouvelle année, un bloc calendrier est ajouté et les droits ne sont ajoutés que s'ils ont été renseignés dans l'interface.

## Limites fonctionnelles connues

- Les onglets Simulation et Statistiques ont été retirés : le suivi courant est regroupé dans la vue Calendrier & soldes.
- Le tableau de synthèse affiche, pour chaque catégorie, les droits saisis, le nombre de jours codés dans le calendrier et le solde calculé (droits moins jours posés). Si les droits ne sont pas renseignés, le solde est affiché « — ».
- Les commentaires ne sont pas encore associés à des cellules du classeur Excel : ils restent gérés en mémoire dans l'application.
- Les règles de report et d'acquisition des droits ne sont pas automatisées ; les droits sont saisis année par année.
- Les formules Excel, macros, objets intégrés et certaines mises en forme avancées peuvent ne pas être préservés parfaitement par ExcelJS. Tester sur une copie du classeur.
- L'import ne prend en charge que la première feuille contenant le nouvel en-tête calendrier.

## Agenda

L'export `.ics` contient les journées CA, RQ et VT de l'année sélectionnée, sous forme d'événements toute la journée.
