# TODO — SpotySalon

Liste unique du reste à faire (G14).

- **Ordre :** la colonne « Ordre » dit quoi faire d'abord ; elle suit les
  dépendances (décider avant de coder, le matériel avant le code). Un changement
  d'ordre se décide avec le propriétaire.
- **Numéro :** la colonne « N° » identifie le sujet (`T01`, `T02`…). Il ne change
  jamais et n'est jamais réattribué (prochain : `T12`). Les documents citent ce
  numéro, jamais l'ordre.
- **Tests :** ils sont dans `docs/CAHIER_DE_TESTS.md` (G13).
- **Fini :** une ligne terminée passe dans l'historique, en bas, avec sa date.

## À faire, par priorité

| Ordre | N° | Demandé le | Sujet | Dépend de | Branche | Pourquoi à cette place |
|---|---|---|---|---|---|---|
| 1 | T03 | 17 déc. 2026 | Remise en service de l'écran : hook v1.4 (temps restant, umask), `lcd-watcher.service`, `LIBRESPOT_ONEVENT`, `lcd-daemon` désactivé ; tests A ; fusion | T02 | `fix/lcd-remise-en-service` | Déjà installé sur le Pi le 17 déc. ; à versionner et valider. |
| 2 | T04 | 17 déc. 2026 | Outils PC : `tools/check.ps1` (contrôles G7) et `tools/deploy.ps1` (copie, installation, `/etc/cnuma-release` avec VERSION et SHA, G5) | T02 | `chore/outils` | Évite les installations à la main (P1, G11). |
| 3 | T05 | 17 déc. 2026 | Encodeur : identifier les GPIO (A, B, bouton) avec `tools/pi/find-encoder-pins.sh`, vérifier l'alimentation du module (3,3 V, P6), inscrire le brochage dans `00_CONTEXT.md` § 2 | — | `feature/encodeur` | Préalable matériel à T06/T07. |
| 4 | T06 | 17 déc. 2026 | Décision : comment piloter pause/lecture et volume sans MPRIS (librespot 0.8.0 n'en a pas) — API Web Spotify, autre récepteur, volume ALSA local… ; options et impacts présentés au propriétaire | — | — | Le choix conditionne tout le code de l'encodeur. |
| 5 | T07 | 17 déc. 2026 | Encodeur : service volume + pause/lecture selon T06, retour sur l'écran | T05, T06 | `feature/encodeur` | |
| 6 | T08 | 17 déc. 2026 | Alimentation : `vcgencmd get_throttled` après plusieurs jours de lecture, noté dans `00_CONTEXT.md` § 2 | — | — | Problème d'alimentation passé ; mesure du 17 déc. faite surtout au repos. |
| 7 | T10 | 17 déc. 2026 | Écran au repos : au démarrage, le watcher affiche `Vol:000 --:--` jusqu'au premier morceau ; message d'attente ou extinction du rétroéclairage à décider avec le propriétaire | T03 | — | Confort, après la remise en service. |
| 8 | T11 | 17 déc. 2026 | `TMPDIR=/tmp` dans `/etc/raspotify/conf` : vérifier si `/tmp` est en RAM (`findmnt /tmp`) ; sinon, décider avec le propriétaire (tmpfs) pour épargner la carte SD (G3) | — | — | Usure de la carte SD, sans urgence. |
| 9 | T09 | 17 déc. 2026 | Ménage : `lcd_daemon.py`, `lcd-marquee.py`, `lcd-daemon.service`, `/usr/local/bin/librespot` 0.7.1 (DT1) — supprimer ou archiver, avec accord | T03 | `chore/menage` | Seulement une fois le reste stable. |

## Historique

| Date | N° | Sujet |
|---|---|---|
| 17 déc. 2026 | T01 | Dépôt initial et socle de méthode repris de HATic (D-04) |
| 17 déc. 2026 | T02 | Commit « état trouvé » : fichiers du Pi d'avant la remise en service, sous `rootfs/` |
