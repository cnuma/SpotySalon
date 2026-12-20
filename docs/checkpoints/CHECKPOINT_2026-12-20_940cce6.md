# Checkpoint du 20 décembre 2026 — `940cce6`

Nano v1.12 (animation « attente de l'heure », T34) en service sur un Nano
328 qui remplace le 168 ; panne de démarrage à froid due au câblage après
soudures, résolue ; liaison filaire vers l'ampli abandonnée (entrée de
l'AVR 235 hors service), remplacée par la seconde LED (T30, D-27).

## État

| Rubrique | Valeur |
|---|---|
| Branche | `feature/nano-attente-heure`, `940cce6` + ce checkpoint, poussée et vérifiée sur le dépôt distant ; contient `feature/ir-filaire` et tout `main` (0 de retard, 9 d'avance) |
| Version | `1.16.1` (inchangée, branche non fusionnée) |
| Déployé sur le Pi | inchangé depuis le checkpoint précédent (`2bc3f82`), non relu aujourd'hui ; aucun fichier de `rootfs/` modifié sur cette branche |
| Nano | clone CH340 ATmega328P à ancien chargeur (`cpu=atmega328old`, 57 600 bauds), v1.12 compilée depuis `0e13b3c`, f1 enregistré ; le 168 retiré a sans doute son chargeur abîmé (`09_PIEGES.md`) |
| Autres branches | `feature/ir-filaire` (contenue dans celle-ci), `docs/ir-deux-diodes` (T30, 4 d'avance / 21 de retard, montage maintenant posé), `feature/radios` (T20, 5 / 23), `docs/referentiel-technique` (fusionnée), non fusionnées |
| Compteurs | prochain D-28 et T38 sur cette branche |
| Dossiers de travail | `SpotySalon` (`main`, à jour), `SpotySalon-attente` (cette branche), `SpotySalon-ir`, `SpotySalon-irfil`, `SpotySalon-radios`, `SpotySalon-referentiel` |
| Matériel | Nano remplacé (328) ; connectique de D7 ajoutée (désormais inutile) ; fil de D4 ressoudé ; soudure sèche suspectée sur la carte d'interface, non localisée ; seconde LED infrarouge posée sur la façade de l'ampli (montage à confirmer par rapport à `ir_diode_deportee.svg`) |
| Hôte du Pi | à redemander au propriétaire ; `raspotify.local` (D-15) |

## Depuis le checkpoint précédent

| Commit | Contenu |
|---|---|
| `f649a14` | Fusion de `main` dans la branche (base de T34) |
| `0e13b3c` | T34 : Nano v1.12, état « attente de l'heure », six LED qui respirent ensemble sur la trame `ATTENTE`, commande `t1` ; cahier N0 à N3 |
| `4f9bcae`, `78471dd` | Panne à froid après soudures, Nano 328, restauration limitée à la zone du programme, trois pièges ; v1.12 sur le 328, N1 refait |
| `c0b3f79`, `aa88a9a` | N2 OK ; T37 (effacement de l'écran, fondu du rétroéclairage) ; L2 KO en f1 et f2, mesure de référence du DVD, f1 remis |
| `940cce6` | D-27 : entrée de l'ampli hors service, liaison filaire abandonnée, seconde LED ; piège, contexte, cahier, TODO |

## Mesures

| Mesure | Valeur |
|---|---|
| `get_throttled` | non relevé |
| Charge / mémoire des services ajoutés (G6) | sans objet (Nano seul) ; v1.12 : 8 546 octets, 377 de mémoire vive |
| Attente de l'heure au démarrage | trame `ATTENTE` de 17,9 s à 50,6 s (Nano 328, 20 déc. 2026) |

## Suite

- Prochaine étape : T34 terminée en test, sauf N3 ; puis T27 et T08 de
  `docs/TODO.md`.
- Tests qui bloquent la fusion de cette branche : N3 (avec H6).
- À décider par le propriétaire : fusion de `feature/nano-attente-heure`
  puis de `docs/ir-deux-diodes` dans `main` ; sort du code de D7 (garder,
  f0 ou retirer) ; idée « la veille coupe le son » (options A à D, futur
  T38).
- Nouveaux pièges : ajoutés à `docs/codex/09_PIEGES.md` (Nano figé après
  soudures, restauration d'une image complète, DTR, entrée filaire à tester
  avec un signal connu).

Reprise : `docs/START_HERE.md`, branche `feature/nano-attente-heure`.
