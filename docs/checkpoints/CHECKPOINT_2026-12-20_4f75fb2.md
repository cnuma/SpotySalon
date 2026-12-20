# Checkpoint du 20 décembre 2026 (fin de chat) — `4f75fb2`

T20 (radios en direct par BP2 à BP4) fusionnée dans `main` en 1.18.0,
avec le référentiel technique à jour ; T38 (page d'accueil) est le sujet
suivant, à ouvrir dans un nouveau chat.

## État

| Rubrique | Valeur |
|---|---|
| Branche | `main`, `4f75fb2` (fusion `1743339` de `feature/radios` + pièges + ce checkpoint), poussée et vérifiée sur le dépôt distant |
| Version | `1.18.0` |
| Déployé sur le Pi | `cfc0111` de `feature/radios` (étiquette 1.14.0) : `facade.py` et `lcd-watcher.py` y sont les versions de la branche, **sans** l'attente de l'heure ni les phases du démarrage (D-24, D-25) ; **redéployer `main` 1.18.0** (17 fichiers), puis `-Verifier` |
| Installé à la main sur le Pi | `mpg123` 1.31.2 ; `/etc/asound.conf` de D-28 (`dmix` + réglage « Spotify » + `pcm.radio`), sauvegarde `/etc/asound.conf.avant-dmix` ; stations BP2 et BP3 en `…-midfi.mp3` |
| Nano | inchangé : v1.12 de `main` |
| Autres branches | `feature/radios` fusionnée (suppression locale et distante à confirmer) ; `docs/t27-reinstallation` (5 commits hors `main`, autre session, dossier `SpotySalon`) ; `docs/referentiel-technique` fusionnée, suppression à confirmer |
| Étiquette | `t20-essai-dmix` (`ac79a39`) : état avant le service radio, à garder |
| Compteurs | prochain D-30 et T39 |
| Dossiers de travail | `SpotySalon` (`docs/t27-reinstallation`), `SpotySalon-radios` (`main`), `SpotySalon-referentiel` |
| Hôte du Pi | à redemander au propriétaire ; `raspotify.local` (D-15) |

## Depuis le checkpoint précédent

| Commit | Contenu |
|---|---|
| `1107c0c` | fusion de `main` dans `feature/radios` : conflits résolus, D-22/D-23 de la branche renumérotées D-28/D-29, page d'accueil T30 → T38 |
| `0988a6f` | référentiel technique (radios, mélangeur, page), `VERSION` 1.18.0 |
| `1743339` | fusion de `feature/radios` dans `main` (D-20, D-21, D-28, D-29 ; `radio.py` v1.2, `reglages.py` v1.5, `facade.py` v1.6, `lcd-watcher.py` v1.8) |
| `4f75fb2` | pièges : numéros pris en parallèle, déploiements croisés |

## Mesures

| Mesure | Valeur |
|---|---|
| Charge, essai du 18 déc. 2026 | librespot 5,7 %, `mpg123` 5,7 % et 6,5 Mo (R18 non refait) |
| Réglage « Spotify » sans radio | non revérifié (relevé du 20 déc. à 0 %, radio peut-être en cours) : `amixer -c 1 sget Spotify`, attendu 100 % |

## Suite

- Premier geste : redéployer `main` 1.18.0 (protection ouverte), puis
  tests H2/H3 et R6.
- Prochaine étape : T38 de `docs/TODO.md` (page d'accueil, branche
  `feature/page-accueil`), puis T27 et T08.
- Tests restants de T20 (non bloquants, propriétaire) : R6, R8, R9, R12,
  R13, R15 à R18, R29.
- Idée du propriétaire, à étudier avec T38 : un autre moyen de revenir de
  la radio à Spotify que le second appui (jugé correct en l'état).
- Nouveaux pièges : deux, dans `09_PIEGES.md` (« Méthode / Git »).

Reprise : `docs/START_HERE.md`, branche `main`.
