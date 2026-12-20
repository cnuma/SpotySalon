# Checkpoint du 20 décembre 2026 (fin de chat) — `d5d989e`

Décision sur D7 inscrite dans `main` : le code de la liaison filaire reste
dans le Nano tel quel (D-27) ; aucun autre changement depuis `ac65f98`.

## État

| Rubrique | Valeur |
|---|---|
| Branche | `main`, `d5d989e` (fusion de `docs/d7-garde`, branche supprimée) + ce checkpoint, poussée et vérifiée sur le dépôt distant |
| Version | `1.17.0` (documentation seule depuis) |
| Déployé sur le Pi | inchangé : `2bc3f82` (1.16.0), non relu aujourd'hui |
| Nano | clone ATmega328P (`cpu=atmega328old`), v1.12 de `main`, f1 enregistré ; code de D7 gardé (propriétaire, 20 déc. 2026) |
| Autres branches | `feature/radios` (T20, D-20, D-21), non fusionnée ; `docs/referentiel-technique` fusionnée, suppression à confirmer |
| Compteurs | prochain D-28 et T38 |
| Dossiers de travail | `SpotySalon` (`main`, à jour), `SpotySalon-radios`, `SpotySalon-referentiel` |
| Matériel | inchangé depuis `ac65f98` ; soudure sèche suspectée sur la carte d'interface, non localisée |
| Hôte du Pi | à redemander au propriétaire ; `raspotify.local` (D-15) |

## Depuis le checkpoint précédent

| Commit | Contenu |
|---|---|
| `87e6a18`, `d5d989e` | D-27 et `nano/README.md` : code de D7 gardé tel quel ; fusion dans `main` |

## Mesures

| Mesure | Valeur |
|---|---|
| `get_throttled` | non relu depuis le 19 déc. 2026 |
| Tensions aux bornes de R1 et R1′ (I10) | non relevées |

## Suite

- Prochaine étape : T27 de `docs/TODO.md` (réinstallation écrite et
  vérifiée), puis T08 et T09.
- Tests restants : I10 (facultatif) ; H4, H15 ; Q3 ; ceux de
  `feature/radios`.
- À décider : idée « la veille coupe le son » (options : garder ; couper le
  son côté Pi ; relancer raspotify ; API Spotify), à noter en T38 si
  retenue.
- Nouveaux pièges : aucun.

Reprise : `docs/START_HERE.md`, branche `main`.
