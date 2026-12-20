# Checkpoint du 20 décembre 2026 (soir) — `ac65f98`

Animation « attente de l'heure » du Nano (T34, v1.12) testée et fusionnée
dans `main` en 1.17.0, avec l'abandon de la liaison filaire (T31, D-27) ;
`main` est de nouveau en accord avec le Nano en service.

## État

| Rubrique | Valeur |
|---|---|
| Branche | `main`, `ac65f98` (fusion de `feature/nano-attente-heure`) + ce checkpoint, poussée et vérifiée sur le dépôt distant |
| Version | `1.17.0` |
| Déployé sur le Pi | inchangé : `2bc3f82` (1.16.0), non relu aujourd'hui ; depuis, seuls `VERSION`, la documentation et le programme du Nano ont changé sur `main` |
| Nano | clone ATmega328P à ancien chargeur (`cpu=atmega328old`), v1.12 de `main`, f1 enregistré (D7 sans effet) |
| Autres branches | `feature/radios` (T20, D-20, D-21), non fusionnée ; `docs/referentiel-technique` fusionnée, suppression à confirmer |
| Branches supprimées | `feature/nano-attente-heure` et `feature/ir-filaire` (fusionnées), avec le dossier `SpotySalon-attente` ; `SpotySalon-irfil` déjà retiré |
| Compteurs | prochain D-28 et T38 |
| Dossiers de travail | `SpotySalon` (`main`, à jour), `SpotySalon-radios`, `SpotySalon-referentiel` |
| Matériel | inchangé depuis le checkpoint `d90b095` (Nano 328, seconde LED D1′, connectique de D7 inutile) ; soudure sèche suspectée sur la carte d'interface, non localisée |
| Hôte du Pi | à redemander au propriétaire ; `raspotify.local` (D-15) |

## Depuis le checkpoint précédent

| Commit | Contenu |
|---|---|
| `0e13b3c` à `a862a8a` | T34 (Nano v1.12), panne à froid après soudures, Nano 328, liaison filaire abandonnée (D-27), pièges |
| `9e9a78f` | Cahier : N3 et H6 OK |
| `a068015`, `7e7c46a`, `ac65f98` | Intégration de `main`, T34 fait, T31 abandonnée, version 1.17.0, fusion dans `main` |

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
- À décider : retirer le code de D7 du Nano ou le passer en `f0` (D-27) ;
  idée « la veille coupe le son » (futur T38).
- Nouveaux pièges : aucun depuis le checkpoint `940cce6`.

Reprise : `docs/START_HERE.md`, branche `main`.
