# Checkpoint du 17 décembre 2026 — `3a54c9f`

Carte SD en lecture seule (T15, D-09) validée et fusionnée dans `main` en
1.9.0, déployée sur le Pi ; procédure d'ouverture de l'écriture corrigée.

## État

| Rubrique | Valeur |
|---|---|
| Branche | `main`, `3a54c9f` + ce checkpoint, poussée et vérifiée sur le dépôt distant ; aucune autre branche |
| Version | `1.9.0` |
| Déployé sur le Pi | `v1.9.0` / `070f886` dans `/etc/cnuma-release` ; les commits suivants ne touchent que la documentation (`deploy.ps1 -Verifier` signalera le SHA) ; `tmp.mount` installé à la main (T11) |
| Protection lecture seule | **active** : `/` en overlay, partition de démarrage en lecture seule ; tout déploiement demande d'ouvrir l'écriture d'abord (`05_BUILD_AND_TEST.md`) |
| Matériel | inchangé : bloc Mean Well à 5,18 V, carte d'interface, Nano et hub (`00_CONTEXT.md` § 2) |
| Hôte du Pi | à redemander au propriétaire (adresse réservée, jamais dans le dépôt) |

## Depuis le checkpoint précédent

| Commit | Contenu |
|---|---|
| `8c45f9f` | Fusion de `feature/sd-lecture-seule`, `1.9.0` : S10 OK, S11 noté OK à tort ; cahier : résultats S3, S6 à S9 de nouveau affichés |
| `070f886` | Fusion de `docs/correction-s11` : S11 corrigé en KO (`/etc/cnuma-release` resté en `v1.7.0`) |
| `3a54c9f` | Fusion de `docs/s11-ok` : S11 OK au 2ᵉ essai ; `disable_bootro` refusé sous la surcouche, procédure d'ouverture corrigée |

Branches `chore/audit-sd`, `feature/sd-lecture-seule`, `docs/correction-s11`
et `docs/s11-ok` supprimées avec l'accord du propriétaire.

## Mesures

| Mesure | Valeur |
|---|---|
| `get_throttled` | `0x0` au démarrage après réglage à 5,18 V (E3) ; non relevé depuis ; E2 après plusieurs jours à faire (T08) |
| Charge / mémoire des services ajoutés (G6) | charge de `lcd-watcher` non relevée ; 761 Mi disponibles avec la protection (S6) |

## Suite

- Prochaine étape : T08 de `docs/TODO.md` : `get_throttled` et
  `journalctl -k` après plusieurs jours de lecture ; puis T09 (ménage) et
  T13 (écran couleur, en attente du choix de l'écran).
- Tests qui bloquent la prochaine fusion : aucun en cours
  (`docs/CAHIER_DE_TESTS.md`).
- Nouveaux pièges : ajoutés à `docs/codex/09_PIEGES.md` (`disable_bootro`
  refusé sous la surcouche, « Last login » figé sous la surcouche).
- Cause du 1er échec de S11 non trouvée.

Reprise : `docs/START_HERE.md`, branche `main`.
