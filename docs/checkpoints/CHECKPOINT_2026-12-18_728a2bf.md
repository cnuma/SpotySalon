# Checkpoint du 18 décembre 2026 — `728a2bf`

T24 (veille automatique après 15 min sans lecture) terminée et fusionnée
dans `main` en 1.12.0 ; décisions D-15 à D-17 (page web de réglage,
sauvegarde des réglages, radios en direct) inscrites sur une branche à part.

## État

| Rubrique | Valeur |
|---|---|
| Branche | `main`, `728a2bf` (fusion de `feature/veille-auto`) + ce checkpoint, poussée et vérifiée sur le dépôt distant |
| Version | `1.12.0` |
| Déployé sur le Pi | `v1.10.0` / `7d22854` (`/etc/cnuma-release`) ; fichiers de `rootfs/` identiques à `main` (`facade.py` v1.1), seule l'étiquette de version est en retard : redéploiement groupé avec le prochain déploiement de code ; protection lecture seule active (`overlay`) |
| Autres branches | `docs/decisions-web-radios` (D-15 à D-17, T17, T18, T20 précisés ; non fusionnée, accord à demander) ; `docs/referentiel-technique` (T25, menée par une autre session dans le dossier `SpotySalon-referentiel`) ; `feature/veille-auto` fusionnée, à supprimer avec accord |
| Matériel | inchangé ; BP5 toujours en défaut (T21) |
| Hôte du Pi | à redemander au propriétaire ; nom local `raspotify.local` vérifié depuis le PC (D-15) |

## Depuis le checkpoint précédent

| Commit | Contenu |
|---|---|
| `c40bc34` | `main` (1.11.0, T23) reprise dans `feature/veille-auto` |
| `61d21e8` à `ddb3a92` | T24 : V6 validé sur PC (accord du propriétaire), V3 et V5 OK, relevé G6, version 1.12.0 |
| `728a2bf` | fusion de `feature/veille-auto` dans `main` |

## Mesures

| Mesure | Valeur |
|---|---|
| `get_throttled` | `0x0` (18 déc. 2026, 16 h 40) |
| Charge / mémoire des services ajoutés (G6) | `facade.py` v1.1 : 6,6 % d'un cœur en moyenne, 8,5 Mo ; `librespot` 0,1 %, 31 Mo |

## Suite

- Prochaine étape (choix du propriétaire) : fusionner
  `docs/decisions-web-radios`, puis T17 (boutons BP2 à BP4), T18 (page web,
  vérifier d'abord sur le Pi la remontée en écriture de D-16) et T20. En
  tête du TODO : T08, T09, T13.
- Tests qui bloquent la prochaine fusion : aucun pour
  `docs/decisions-web-radios` (documentation seule).
- Nouveaux pièges : deux sessions dans le même dossier de travail
  (`docs/codex/09_PIEGES.md`).

Reprise : `docs/START_HERE.md`, branche `main`.
