# TODO — SpotySalon

Liste unique du reste à faire (G14).

- **Ordre :** la colonne « Ordre » dit quoi faire d'abord ; elle suit les
  dépendances (décider avant de coder, le matériel avant le code). Un changement
  d'ordre se décide avec le propriétaire.
- **Numéro :** la colonne « N° » identifie le sujet (`T01`, `T02`…). Il ne change
  jamais et n'est jamais réattribué (prochain : `T13`). Les documents citent ce
  numéro, jamais l'ordre.
- **Tests :** ils sont dans `docs/CAHIER_DE_TESTS.md` (G13).
- **Fini :** une ligne terminée passe dans l'historique, en bas, avec sa date.

## À faire, par priorité

| Ordre | N° | Demandé le | Sujet | Dépend de | Branche | Pourquoi à cette place |
|---|---|---|---|---|---|---|
| 1 | T03 | 17 déc. 2026 | Remise en service de l'écran : hook v1.4 (temps restant, umask), `lcd-watcher.service`, `LIBRESPOT_ONEVENT`, `lcd-daemon` désactivé ; tests A ; fusion | T02 | `fix/lcd-remise-en-service` | Déjà installé sur le Pi le 17 déc. ; à versionner et valider. |
| 2 | T04 | 17 déc. 2026 | Outils PC : `tools/check.ps1` (contrôles G7) et `tools/deploy.ps1` (copie, installation, `/etc/cnuma-release` avec VERSION et SHA, G5) | T02 | `chore/outils` | Évite les installations à la main (P1, G11). |
| 3 | T08 | 17 déc. 2026 | Alimentation : `vcgencmd get_throttled` après plusieurs jours de lecture, noté dans `00_CONTEXT.md` § 2 | — | — | Problème d'alimentation passé ; mesure du 17 déc. faite surtout au repos. |
| 4 | T12 | 17 déc. 2026 | Écran de repos (D-08) : quand la sortie passe sur le téléphone, le dernier morceau défile sans fin ; au démarrage, `Vol:000 --:--` (ex-T10) ; après `systemctl restart raspotify`, le temps continue de décompter jusqu'à `-0:00` (aucun événement envoyé). Afficher seulement `SpotiPi - Salon`, écran toujours allumé ; tests à ajouter au cahier | T03 | `fix/lcd-ecran-repos` | Défaut visible au quotidien ; après la fusion de T03. |
| 5 | T11 | 17 déc. 2026 | `TMPDIR=/tmp` dans `/etc/raspotify/conf` : vérifier si `/tmp` est en RAM (`findmnt /tmp`) ; sinon, décider avec le propriétaire (tmpfs) pour épargner la carte SD (G3) | — | — | Usure de la carte SD, sans urgence. |
| 6 | T09 | 17 déc. 2026 | Ménage : `lcd_daemon.py`, `lcd-marquee.py`, `lcd-daemon.service`, `/usr/local/bin/librespot` 0.7.1 (DT1) — supprimer ou archiver, avec accord | T03 | `chore/menage` | Seulement une fois le reste stable. |

## Historique

| Date | N° | Sujet |
|---|---|---|
| 17 déc. 2026 | T01 | Dépôt initial et socle de méthode repris de HATic (D-04) |
| 17 déc. 2026 | T02 | Commit « état trouvé » : fichiers du Pi d'avant la remise en service, sous `rootfs/` |
| 17 déc. 2026 | T05 | Brochage de l'encodeur relevé : A/B GPIO23/24, bouton GPIO25 (`00_CONTEXT.md` § 2) |
| 17 déc. 2026 | T06 | Abandonné : encodeur non activé (D-06) |
| 17 déc. 2026 | T07 | Abandonné : encodeur non activé (D-06) |
| 17 déc. 2026 | T10 | Regroupé dans T12 (écran de repos, D-08) |
