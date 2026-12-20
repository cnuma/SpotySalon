# Checkpoint du 20 décembre 2026 (fin de chat) — `85ceb3c`

T38 (page d'accueil : en cours avec pochette, volume général du DAC,
boutons des radios et « Arrêter la radio ») fusionnée dans `main` en
1.19.0, avec D-30 (volume de départ à −30 dB) ; branche supprimée.

## État

| Rubrique | Valeur |
|---|---|
| Branche | `main`, `85ceb3c` (fusion de `feature/page-accueil`) + pièges et ce checkpoint, poussée et vérifiée sur le dépôt distant |
| Version | `1.19.0` |
| Déployé sur le Pi | `57e51e5` de `feature/page-accueil` : fichiers de `rootfs/` identiques à `main` 1.19.0, seule l'étiquette `/etc/cnuma-release` diffère (`v1.18.0 57e51e5`) ; redéployer `main` (protection ouverte) pour l'aligner, puis `-Verifier` |
| Protection de la carte | ouverte à la fin du chat (`ext4`) : à refermer si ce n'est pas fait (`05_BUILD_AND_TEST.md`, « Carte SD en lecture seule ») |
| Installé à la main sur le Pi | inchangé : `mpg123` 1.31.2 ; `/etc/asound.conf` de D-28 |
| Nano | inchangé : v1.12 de `main` |
| Autres branches | `feature/page-accueil` supprimée (locale et distante) ; `docs/t27-reinstallation` (autre session, dossier `SpotySalon`) ; `feature/radios` et `docs/referentiel-technique` fusionnées, suppression à confirmer |
| Étiquette | `t20-essai-dmix` (`ac79a39`) : à garder |
| Compteurs | prochain D-31 et T39 |
| Dossiers de travail | `SpotySalon` (`docs/t27-reinstallation`), `SpotySalon-radios` (`main`), `SpotySalon-referentiel` ; `SpotySalon-accueil` supprimé |
| Hôte du Pi | à redemander au propriétaire ; `raspotify.local` (D-15) |

## Depuis le checkpoint précédent

| Commit | Contenu |
|---|---|
| `567bd48` | T38 : `reglages.py` v1.6 (accueil, `/etat`, `/volume`, `/bouton`, réglages sur `/reglages`), `facade.py` v1.7 (appuis de la page), hook v1.6 (`COVER_URL`), groupe `audio`, tests U1 à U14 |
| `57e51e5` | D-30 : volume général à −30 dB au démarrage de la page, sauf lecture en cours |
| `b746071` | statut à la fusion : U5 à U14 OK, `VERSION` 1.19.0, T38 dans l'historique |
| `85ceb3c` | fusion de `feature/page-accueil` dans `main` |

## Mesures

| Mesure | Valeur |
|---|---|
| Volume du DAC au démarrage (U9) | 97 (−30 dB), retour du propriétaire, 20 déc. 2026 |
| Charge de `reglages-web`, page ouverte (U13, G6) | jugée OK par le propriétaire, chiffres non relevés |
| `get_throttled` | non relevé |

## Suite

- Premier geste : refermer la protection si elle est encore ouverte (ou
  redéployer `main` 1.19.0 d'abord pour l'étiquette, puis refermer).
- Prochaine étape : T27 de `docs/TODO.md` (réinstallation, autre session
  en cours sur `docs/t27-reinstallation`), puis T08 et T09.
- Tests qui bloquent la prochaine fusion : aucun sur `main` ; U4 non
  rapporté à part (couvert par U5 à U14) ; restent de T20, non bloquants :
  R6, R8, R9, R12, R13, R15 à R18, R29.
- Nouveaux pièges : deux, dans `09_PIEGES.md` (« Méthode / Git »).

Reprise : `docs/START_HERE.md`, branche `main`.
