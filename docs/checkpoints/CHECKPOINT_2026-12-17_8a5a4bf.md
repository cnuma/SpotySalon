# Checkpoint du 17 décembre 2026 — `8a5a4bf`

`/tmp` en RAM (T11, 1.8.0), alimentation réglée à 5,18 V, carte SD passée en
lecture seule (T15, D-09) sur `feature/sd-lecture-seule`, en recette.

## État

| Rubrique | Valeur |
|---|---|
| Branche | `feature/sd-lecture-seule`, `8a5a4bf` + ce checkpoint, poussée et vérifiée sur le dépôt distant ; `main` à `ef42d91` (1.8.0) |
| Autres branches | `chore/audit-sd` fusionnée dans `main`, suppression à faire avec l'accord du propriétaire |
| Version | `1.8.0` (`main`) ; `1.9.0` prévue à la fusion de `feature/sd-lecture-seule` |
| Déployé sur le Pi | `v1.7.0` / `63939da` dans `/etc/cnuma-release` ; fichiers déployés identiques à `main` ; `tmp.mount` installé à la main (T11) |
| Protection lecture seule | **active** : `/` en overlay, partition de démarrage en lecture seule, échange supprimé ; tout déploiement demande d'ouvrir l'écriture d'abord (`05_BUILD_AND_TEST.md`) |
| Matériel | bloc Mean Well réglé à 5,18 V à l'entrée de la carte d'interface ; carte d'interface, Nano et hub décrits dans `00_CONTEXT.md` § 2 |
| Hôte du Pi | à redemander au propriétaire (adresse réservée, jamais dans le dépôt) |

## Depuis le checkpoint précédent

| Commit | Contenu |
|---|---|
| `0c682c1` | Relevés : sous-tension au démarrage, `/tmp` sur la carte, T13 (écran couleur, en attente) |
| `b481504` | Fusion de `chore/tmp-ram` (T11), `1.8.0` : `/tmp` en RAM, tests S1 à S5 OK ; 5,18 V et E3 OK ; R8 (coupure brutale par le Nano) |
| `28d725a` | D-09 : carte SD écrite seulement lors des mises à jour ; T15 (regroupe T14) |
| `ef42d91` | Fusion de `chore/audit-sd` : `tools/pi/audit-ecritures-sd.sh`, 925 Ko/h écrits avant T15 |
| `05af521` → `8a5a4bf` | T15 : `deploy-install.sh` v1.1 (refus si overlay), méthode A, procédure, activation sur le Pi ; S6 à S9 OK |

## Mesures

| Mesure | Valeur |
|---|---|
| `get_throttled` | `0x0` au démarrage après réglage à 5,18 V (E3) ; `0x50000` avant ; E2 après plusieurs jours à faire |
| Écritures sur la carte SD | 0 Ko en 15 min de lecture avec la protection (S7) ; 925 Ko/h avant |
| Mémoire | 761 Mi disponibles avec la protection, sans échange |
| Charge de `lcd-watcher` (G6) | non relevée |

## Suite

- Prochaine étape : finir T15 : S10 (coupure par le Nano en pleine lecture),
  puis S11 avec le déploiement réel de la 1.9.0 (ouvrir l'écriture,
  redémarrer, déployer, refermer, redémarrer), puis fusion dans `main` avec
  accord. Ensuite T08 (E2), T09, T13 de `docs/TODO.md`.
- Tests qui bloquent la prochaine fusion : S10, S11 (`docs/CAHIER_DE_TESTS.md`).
- Nouveaux pièges : ajoutés à `docs/codex/09_PIEGES.md` (`$` dans `ssh "…"`
  depuis PowerShell, `findmnt` à plusieurs chemins, protection lecture seule
  active, bits de `get_throttled`, journal non persistant, ST7701S).

Reprise : `docs/START_HERE.md`, branche `feature/sd-lecture-seule`.
