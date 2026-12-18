# Checkpoint du 18 décembre 2026 — `fd437ab`

Photos du boîtier dans le référentiel (T25), deux relevés ajoutés à T28,
et D-22 (qualité audio Spotify : normalisation coupée, format S32)
fusionnée dans `main` après le test d'écoute Q2.

## État

| Rubrique | Valeur |
|---|---|
| Branche | `main`, `fd437ab` (fusion de `docs/audio-spotify`) + ce checkpoint, poussée et vérifiée sur le dépôt distant |
| Version | `1.14.0` (documentation seule depuis `11dae95`) |
| Déployé sur le Pi | étiquette `v1.13.0` / `f129605` au dernier relevé ; le Pi a servi depuis aux essais de `feature/radios` (D-20, `dmix`) : écart Pi/`main` à relever par `deploy.ps1 -Verifier` |
| Config Raspotify sur le Pi | modifiée à la main le 18 déc. 2026 (D-22), enregistrée sur la carte (copie `/media/root-ro` vérifiée) ; `rootfs/etc/raspotify/conf` mis à jour d'après le bilan, pas encore comparé au Pi |
| Autres branches | `feature/radios` (T20, D-20, D-21, autre session, non fusionnée) ; `docs/ir-deux-diodes` (seconde diode infrarouge, numérotée T30, non fusionnée) ; `docs/decisions-web-radios` fusionnée, à supprimer avec accord |
| Compteurs | décisions : prochain D-23 sur `main` (D-20, D-21 sur `feature/radios`) ; sujets : `main` dit « prochain T30 », mais T30 est pris sur `docs/ir-deux-diodes` : à corriger à sa fusion |
| Dossiers de travail | `SpotySalon` (`main` local en `8e16110`, en retard sur le dépôt distant : `git pull` quand il est libre), `SpotySalon-radios` (`feature/radios`), `SpotySalon-referentiel` (détaché, gardé pour le schéma de 2022) |
| Matériel | inchangé ; BP5 en défaut (T21) ; câble Ethernet du Pi et LED de BP5 vus sur photo, à vérifier (T28) |
| Hôte du Pi | à redemander au propriétaire ; `raspotify.local` (D-15) |

## Depuis le checkpoint précédent

| Commit | Contenu |
|---|---|
| `dcb84ad`, `c9a0ca3` | T25 : 6 photos du boîtier (sans métadonnées) dans `02_MATERIEL.md` |
| `915d731`, `d87f7b1` | T28 : liaison réseau du Pi et LED de BP5 à vérifier |
| `dc23b2f` à `fd437ab` | D-22 : config Raspotify reportée du Pi, pièges, contrôle en lecture seule, tests Q1 et Q2 OK |

## Mesures

| Mesure | Valeur |
|---|---|
| `get_throttled` | non relevé depuis le checkpoint `11dae95` |
| Charge / mémoire des services ajoutés (G6) | aucun service ajouté sur `main` |

## Suite

- Prochaine étape : T25 de `docs/TODO.md`, seulement le schéma EasyEDA de
  2022 à déposer dans `transfert/` ; puis T27 (réinstallation complète) et
  T08 (alimentation). Côté autre session : T20 sur `feature/radios`.
- Tests à faire : Q3 (config Raspotify après redémarrage) ; ceux de
  `feature/radios` qui bloquent sa fusion (`docs/CAHIER_DE_TESTS.md` sur
  cette branche).
- Nouveaux pièges : `LIBRESPOT_DEVICE=hw:…` interdit, `/etc/raspotify`
  réservé à root, vérifier un enregistrement par `/media/root-ro`
  (`docs/codex/09_PIEGES.md`).

Reprise : `docs/START_HERE.md`, branche `main`.
