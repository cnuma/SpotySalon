# TODO — SpotySalon

Liste unique du reste à faire (G14).

- **Ordre :** la colonne « Ordre » dit quoi faire d'abord ; elle suit les
  dépendances (décider avant de coder, le matériel avant le code). Un changement
  d'ordre se décide avec le propriétaire.
- **Numéro :** la colonne « N° » identifie le sujet (`T01`, `T02`…). Il ne change
  jamais et n'est jamais réattribué (prochain : `T16`). Les documents citent ce
  numéro, jamais l'ordre.
- **Tests :** ils sont dans `docs/CAHIER_DE_TESTS.md` (G13).
- **Fini :** une ligne terminée passe dans l'historique, en bas, avec sa date.

## À faire, par priorité

| Ordre | N° | Demandé le | Sujet | Dépend de | Branche | Pourquoi à cette place |
|---|---|---|---|---|---|---|
| 1 | T08 | 17 déc. 2026 | Alimentation : `vcgencmd get_throttled` après plusieurs jours de lecture, noté dans `00_CONTEXT.md` § 2 | — | — | Problème d'alimentation passé ; sous-tension relevée pendant un démarrage le 17 déc. (`0x50000`) : chercher la cause (câble, connexion, tension du bloc) et relire `journalctl -k \| grep -i voltage` après plusieurs jours. |
| 2 | T09 | 17 déc. 2026 | Ménage : `lcd_daemon.py`, `lcd-marquee.py`, `lcd-daemon.service`, `/usr/local/bin/librespot` 0.7.1 (DT1) — supprimer ou archiver, avec accord | T03 | `chore/menage` | Seulement une fois le reste stable. |
| 3 | T13 | 17 déc. 2026 | Écran couleur avec pochette (`COVERS` de librespot) à la place du LCD 16×2 : en attente du choix de l'écran. Écarté : dalle 2,86" 376×960 ST7701S « SPI+RGB » (sortie DPI, environ 23 fils, broches I2C prises, séquence d'initialisation du vendeur manquante). Préférer HDMI ou DSI | choix de l'écran | — | Le propriétaire cherche un autre écran. |

## Historique

| Date | N° | Sujet |
|---|---|---|
| 17 déc. 2026 | T01 | Dépôt initial et socle de méthode repris de HATic (D-04) |
| 17 déc. 2026 | T02 | Commit « état trouvé » : fichiers du Pi d'avant la remise en service, sous `rootfs/` |
| 17 déc. 2026 | T03 | Remise en service de l'écran (hook v1.4, `lcd-watcher.service`, `LIBRESPOT_ONEVENT`), tests A1 à A10 OK, fusionnée dans `main` en 1.5.0 |
| 17 déc. 2026 | T04 | Outils PC : `tools/check.ps1`, `tools/deploy.ps1` (+ `deploy-install.sh`), splash v1.1 avec version et commit ; tests D1 à D6 OK, fusionnée dans `main` en 1.7.0 |
| 17 déc. 2026 | T05 | Brochage de l'encodeur relevé : A/B GPIO23/24, bouton GPIO25 (`00_CONTEXT.md` § 2) |
| 17 déc. 2026 | T06 | Abandonné : encodeur non activé (D-06) |
| 17 déc. 2026 | T07 | Abandonné : encodeur non activé (D-06) |
| 17 déc. 2026 | T10 | Regroupé dans T12 (écran de repos, D-08) |
| 17 déc. 2026 | T14 | Regroupé dans T15 (carte SD en lecture seule, D-09) |
| 17 déc. 2026 | T12 | Écran de repos (D-08) : `SpotiPi - Salon` seul à l'arrêt, au démarrage et au redémarrage de Raspotify ; hook v1.5, watcher v1.4 ; tests A11 à A16 OK, fusionnée dans `main` en 1.6.0 |
| 17 déc. 2026 | T11 | `/tmp` en RAM par `tmp.mount` (copie de celui de systemd), plus aucun morceau écrit sur la carte SD ; tests S1 à S5 OK, fusionnée dans `main` en 1.8.0 |
| 17 déc. 2026 | T15 | Carte SD écrite seulement lors des mises à jour (D-09) : protection lecture seule de Raspberry Pi OS (surcouche en RAM, partition de démarrage en lecture seule, échange supprimé), `deploy-install.sh` v1.1 qui refuse d'installer protection active, audit des écritures ; tests S6 à S10 OK, fusionnée dans `main` en 1.9.0 ; S11 KO au 1er essai, OK au 2ᵉ depuis `main` (Pi en `v1.9.0 070f886`) |
