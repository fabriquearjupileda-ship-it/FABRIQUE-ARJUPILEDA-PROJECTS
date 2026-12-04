# Spécifications fonctionnelles — multi-années

- Vue principale unique « Calendrier & soldes » regroupant le tableau de synthèse et le calendrier annuel.
- Tableau de synthèse avec les colonnes Type, Droits, Posés et Solde pour CA, RQ et VT.
- Saisie directe des droits dans le tableau ; le nombre de jours posés est calculé à partir des codes du calendrier et le solde vaut Droits moins Posés.
- Si les droits d'une catégorie ne sont pas renseignés, la cellule Solde affiche « — » ; aucun droit fictif n'est attribué.
- Calendrier annuel interactif sur 12 mois.
- Gestion simultanée de plusieurs exercices à partir de 2025.
- Droits CA, RQ et VT indépendants par année.
- Codes calendrier CA, RQ, VT, WE, F et NV.
- Edition et suppression d'une journée.
- Import et export du format Excel multi-années décrit dans `FORMAT-EXCEL.md`.
- Export iCalendar pour l'année sélectionnée.
- Chargement facultatif des jours fériés français.

Les onglets Simulation et Statistiques sont supprimés. L'année 2024 et les années antérieures sont exclues de l'import et ne doivent pas être modifiées lors de l'export.
