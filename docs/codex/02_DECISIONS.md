# 02 — Décisions

Format : contexte, décision, options étudiées, justification, conséquences,
date, statut (proposé, accepté, remplacé, abandonné). Une décision acceptée
ne se modifie pas en silence : elle est remplacée par une nouvelle décision
qui cite la précédente. Prochain numéro : D-06.

## D-01 — Raspotify comme seul lecteur

- Date : 17 décembre 2026 — Statut : accepté (constat)
- Décision : Raspotify (librespot) est le seul récepteur audio ; Volumio et les
  essais précédents ne sont plus installés.
- Justification : inventaire du 17 décembre 2026 : seul `raspotify.service`
  tourne, aucun autre lecteur installé.

## D-02 — Chaîne d'affichage par le hook librespot

- Date : 17 décembre 2026 — Statut : accepté
- Décision : l'écran est alimenté par le hook `LIBRESPOT_ONEVENT`
  (`spotify-event.sh`) qui écrit l'état en RAM (`/run/librespot`), lu par
  `lcd-watcher.py`. On reprend la génération v1.3 (septembre 2025) plutôt que
  de la réécrire.
- Options étudiées : réécrire un service unique ; réparer l'ancien
  `lcd_daemon.py`.
- Justification : la v1.3 affiche déjà tout ce qui est demandé (titre,
  artiste, volume, temps restant) ; il ne manquait que le branchement.
- Conséquences : `lcd_daemon.py` et `lcd-daemon.service` sont abandonnés
  (D-03).

## D-03 — Abandon de `lcd-daemon`

- Date : 17 décembre 2026 — Statut : accepté
- Décision : `lcd-daemon.service` est désactivé ; ses fichiers restent sur le
  Pi jusqu'au ménage (T09).
- Justification : il lit `/run/nowplaying.json`, que plus rien n'écrit, et
  entre en conflit avec le watcher pour l'écran.

## D-04 — Dépôt public et socle de méthode HATic

- Date : 17 décembre 2026 — Statut : accepté
- Décision : dépôt public `cnuma/SpotySalon`, règles de méthode reprises de
  HATic (`SOCLE_MANIFEST.md`).
- Options étudiées : dépôt privé ; reprendre `cnuma/volumioCase` (nom
  inadapté, code obsolète) ; Git local seulement.
- Conséquences : aucun secret ni adresse dans le dépôt (G9) ; `volumioCase`
  reste intact et est cité comme origine.

## D-05 — Fichiers du Pi sous `rootfs/`, commandes par le propriétaire

- Date : 17 décembre 2026 — Statut : accepté
- Décision : les fichiers installés sur le Pi sont versionnés sous `rootfs/`
  à leur chemin réel. Les commandes sur le Pi (récupération, déploiement,
  tests) sont lancées par le propriétaire, par copier-coller.
- Options étudiées : accès SSH direct de l'agent par clé.
- Justification : pas de nouvel accès au Pi à créer ni à protéger.
