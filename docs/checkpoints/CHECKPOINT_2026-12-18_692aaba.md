# Checkpoint du 18 décembre 2026 — `692aaba`

T13 réorienté : la couleur n'est plus obligatoire, un OLED SSD1322 256×64 est
le candidat ; sujet mis en attente, le propriétaire traite un autre sujet
d'abord. Rien n'a changé sur le Pi depuis le checkpoint `3a54c9f`.

## État

| Rubrique | Valeur |
|---|---|
| Branche | `main`, `692aaba` + ce checkpoint, poussée et vérifiée sur le dépôt distant ; aucune autre branche |
| Version | `1.9.0` |
| Déployé sur le Pi | `v1.9.0` / `070f886` dans `/etc/cnuma-release` ; les commits suivants ne touchent que la documentation (`deploy.ps1 -Verifier` signalera le SHA) ; `tmp.mount` installé à la main (T11) |
| Protection lecture seule | **active** : `/` en overlay, partition de démarrage en lecture seule ; tout déploiement demande d'ouvrir l'écriture d'abord (`05_BUILD_AND_TEST.md`) |
| Matériel | inchangé dans le boîtier ; OLED SSD1322 non monté, non modifié (toujours en mode 80XX) |
| Hôte du Pi | à redemander au propriétaire (adresse réservée, jamais dans le dépôt) |

## Depuis le checkpoint précédent

| Commit | Contenu |
|---|---|
| `692aaba` | Fusion de `docs/t13-ssd1322` : T13 sans obligation de couleur, candidat OLED 2,80" SSD1322, mode 80XX d'usine (R6 et R8), 4SPI en déplaçant R6 sur R5, prochaines étapes |

Branche `docs/t13-ssd1322` supprimée avec l'accord du propriétaire.

## Mesures

| Mesure | Valeur |
|---|---|
| `get_throttled` | `0x0` au démarrage après réglage à 5,18 V (E3) ; non relevé depuis ; E2 après plusieurs jours à faire (T08) |
| Charge / mémoire des services ajoutés (G6) | charge de `lcd-watcher` non relevée ; 761 Mi disponibles avec la protection (S6) |

## Suite

- Prochaine étape : le propriétaire présente un autre sujet, à inscrire dans
  `docs/TODO.md` (prochain numéro `T16`) ; sinon T08, T09, puis T13 (étapes
  dans sa ligne du TODO).
- Tests qui bloquent la prochaine fusion : aucun en cours
  (`docs/CAHIER_DE_TESTS.md`).
- Nouveaux pièges : aucun.

Reprise : `docs/START_HERE.md`, branche `main`.
