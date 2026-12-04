# Gestion des congés — description du projet

## 1. Objectif

Application web locale de gestion des congés avec calendrier, droits annuels, simulations, statistiques, import/export Excel et export iCalendar. Le classeur Excel reste le référentiel d'échange.

## 2. Gestion multi-années

Le format de référence regroupe plusieurs exercices dans une même feuille Excel. L'application prend en charge les années à partir de 2025. L'année 2024 et les années antérieures sont volontairement exclues de l'import, du modèle de données et des mises à jour d'export.

Chaque année possède indépendamment :
- son calendrier de janvier à décembre ;
- ses droits CA, RQ et VT ;
- ses commentaires de journées dans la session.

Le changement d'année sélectionne les données correspondantes sans réinitialiser les autres exercices. Une année créée dans l'application est vide et ne reçoit aucun droit par défaut.

## 3. Format Excel

### Droits

- A : `Droits`
- B : année
- C : code (`CA`, `RQ`, `VT`)
- D : montant du droit

### Calendrier

La ligne d'en-tête porte `Information` en A, `Année` en B, `Mois` en C et les numéros 1 à 31 de D à AH.

Chaque ligne de calendrier porte `Calendrier` en A, l'année en B, le mois en C et les codes de journée en D à AH.

Codes reconnus : CA, RQ, VT, WE, F et NV. Les cellules correspondant à des jours inexistants ne sont pas interprétées comme des dates.

L'export met à jour les exercices pris en charge dans le classeur source, ajoute un bloc pour une année nouvelle et laisse intacts les blocs 2024 et antérieurs. Les droits non renseignés ne sont pas inventés.

## 4. Fonctions

- Calendrier annuel interactif et édition des journées.
- Tableau des droits, consommations et soldes par catégorie.
- Simulation indicative de congés.
- Statistiques de l'année sélectionnée.
- Import et export Excel multi-années.
- Export iCalendar pour l'année sélectionnée.
- Chargement facultatif des jours fériés français.

## 5. Règles restant à confirmer

Les règles d'acquisition et de report des droits, le décompte particulier des CA/RQ/VT, le traitement des jours travaillés exceptionnellement et la signification métier du code NV ne sont pas déduits automatiquement. La simulation actuelle compte les jours du lundi au vendredi hors jours codés F.

## 6. Architecture

Application front-end en HTML, CSS et JavaScript natif. ExcelJS est chargé depuis jsDelivr pour la lecture et l'écriture des classeurs. L'application fonctionne dans le navigateur via un serveur HTTP local. Les données ne sont pas envoyées à un serveur applicatif.
