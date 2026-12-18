# Checkpoint du 18 décembre 2026 — `11dae95`

T18 (page de réglage `http://raspotify.local`, D-15, D-16, D-19)
terminée et fusionnée dans `main` en 1.14.0 ; T25 (référentiel technique)
fusionnée par l'autre session juste avant.

## État

| Rubrique | Valeur |
|---|---|
| Branche | `main`, `11dae95` (fusion de `feature/page-web`) + ce checkpoint, poussée et vérifiée sur le dépôt distant |
| Version | `1.14.0` |
| Déployé sur le Pi | `v1.13.0` / `f129605` (`/etc/cnuma-release`) : 11 fichiers de `rootfs/` identiques à `main` (`deploy.ps1 -Verifier`), seule l'étiquette est en retard ; protection lecture seule active |
| Réglages sur le Pi | `/etc/spotysalon/reglages.json` (hors dépôt) : délai remis à 15 min par le propriétaire (W12) ; BP2 France Culture, BP3 France Inter |
| Autres branches | `docs/decisions-web-radios` fusionnée, à supprimer avec accord ; `feature/page-web` supprimée |
| Référentiel (`docs/technique/`) | à jour de la 1.13.0 (autre session) : T18 à y ajouter |
| Matériel | inchangé ; BP5 toujours en défaut (T21) |
| Hôte du Pi | à redemander au propriétaire ; `raspotify.local` (D-15) |

## Depuis le checkpoint précédent

| Commit | Contenu |
|---|---|
| `31573dd` à `6057727` | couche réelle relevée, essai de D-16 (piège de la refermeture), D-19 |
| `f129605` | T18 : `reglages.py` v1.0, trois unités, `facade.py` v1.3, déploiement v1.2 / v1.3, simulations |
| `855a77a` à `63f4a8b` | T20 précisée (station et titre à l'écran) ; W1 à W12 OK ; T18 fait, 1.14.0 |
| `46cdcf2` | fusion de T25 par l'autre session |
| `11dae95` | fusion de `feature/page-web` (conflits TODO et cahier résolus) |

## Mesures

| Mesure | Valeur |
|---|---|
| `get_throttled` | non relevé depuis 16 h 40 (`0x0`) |
| Charge / mémoire des services ajoutés (G6) | `reglages-web` : non relevé (W12 OK sans chiffres) ; `facade.py` v1.3 non relevé (v1.2 : 7,9 %, 8,5 Mo) |

## Suite

- Prochaine étape (propriétaire) : T20, radios en direct par BP2 à BP4
  (D-17) : lecteur, partage du DAC avec librespot (`dmix` à tester, P2),
  station et titre à l'écran, deux questions ouvertes de D-17. En tête du
  TODO : T25, T27, T08.
- Tests qui bloquent la prochaine fusion : aucun en attente.
- Nouveaux pièges : couche réelle impossible à refermer après une
  suppression ; suppression de branche enchaînée après une fusion
  (`docs/codex/09_PIEGES.md`).

Reprise : `docs/START_HERE.md`, branche `main`.
