# Convention Excel — format multi-années

## Droits

| Colonne | Contenu |
|---|---|
| A | `Droits` |
| B | Année |
| C | Code : CA, RQ ou VT |
| D | Nombre de jours |

## Calendrier

La ligne d'en-tête contient `Information` en A, `Année` en B, `Mois` en C, puis les numéros 1 à 31 en D à AH.

Chaque ligne de données contient `Calendrier` en A, l'année en B, le numéro du mois (1 à 12) en C et les codes des journées en D à AH.

## Import et export

- Tous les blocs à partir de 2025 sont pris en charge.
- 2024 et les années antérieures sont volontairement ignorées.
- Les codes reconnus sont CA, RQ, VT, WE, F et NV.
- Les jours inexistants d'un mois ne sont pas importés.
- L'export met à jour les blocs des années gérées et laisse intacts les blocs 2024 et antérieurs.
- Une année absente est ajoutée au bas de la feuille lors de l'export.
- Les droits non renseignés ne sont pas inventés ; ils ne sont ajoutés au classeur que s'ils ont été saisis.

Le classeur source est conservé en mémoire pendant la session afin de préserver les feuilles et mises en forme autant que possible.
