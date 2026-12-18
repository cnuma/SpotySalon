# Checkpoint du 18 décembre 2026 — `ee463b2`

Ampli Harman Kardon commandé par infrarouge depuis le Nano (T23, Nano
v1.10, carte sur D4) et veille automatique après 15 min sans lecture (T24,
`facade.py` v1.1, déployé) : tests presque tous OK, rien de fusionné.

## État

| Rubrique | Valeur |
|---|---|
| Branche | `feature/veille-auto`, `ee463b2` + ce checkpoint, poussée et vérifiée sur le dépôt distant ; tirée de `feature/ir-ampli` (`d4d8bf3`), qu'elle contient. Ordre de fusion dans `main` : `feature/ir-ampli` puis `feature/veille-auto` (ou cette dernière seule, qui contient les deux), avec accord. `feature/nano-veille` et `docs/todo-nano-boutons` : fusionnées, à supprimer avec accord |
| Version | `1.10.0` (inchangée ; à faire évoluer à la fusion, G12) |
| Déployé sur le Pi | `v1.10.0` / `7d22854` (`/etc/cnuma-release`, 15:37), depuis `feature/veille-auto` : `facade.py` v1.1 ; aucun fichier de `rootfs/` modifié depuis |
| Protection lecture seule | refermée après ce checkpoint : `overlay` après redémarrage, `deploy.ps1 -Verifier` OK (Pi conforme au dépôt, configuration sur la carte SD) |
| Nano | ATmega168, `nano/spotysalon-nano` **v1.10** téléversé le 18 déc. 2026 (COM9 sur le PC) |
| Matériel | nouvelle petite carte infrarouge sur D4 du Nano (montage de HAPanel en 5 V, 68 Ω, 2N4401 ; connecteur GND – D4 – +5V) : `00_CONTEXT.md` § 2, `docs/images/ir_ampli_cablage.svg` ; BP5 toujours en défaut (T21) |
| Hôte du Pi | à redemander au propriétaire (jamais dans le dépôt) |

## Depuis le checkpoint précédent

| Commit | Contenu |
|---|---|
| `a53a1c6` à `0325d49` | T23 : Nano v1.10 (NEC, constructeur `80 70`, porteuse 38 kHz vérifiée au désassemblage), D-13, montage repris de HAPanel, schéma SVG |
| `d2e1517` à `d4d8bf3` | T23 : téléversement, séquences vues sur le port série, I2 et I4 à I9 OK |
| `7d22854` à `e716acc` | T24 : `facade.py` v1.1, D-14, V1 (PC) et V4 OK, procédure du délai de test en deux blocs |
| `ee463b2` | Contexte : Nano v1.10, carte IR en place, `facade.py` v1.1 déployé |

## Mesures

| Mesure | Valeur |
|---|---|
| `get_throttled` | non relevé depuis le checkpoint précédent (`0x0` le 18 déc. 2026 à 12 h 27) |
| Charge / mémoire des services ajoutés (G6) | `facade.py` v1.1 non relevé (v1.0 : 6,7 % d'un cœur, 8 Mo) ; Nano v1.10 : 7 694 octets sur 14 336, 344 octets de RAM sur 1 024 |

## Suite

- Prochaine étape : terminer T23 (I3) et T24
  (V5, V3, V6 ; V2 facultatif), puis fusion dans `main` avec accord, et
  relevé G6 de `facade.py` v1.1. Ensuite T08, T09 de `docs/TODO.md`.
- Tests qui bloquent la prochaine fusion : I3 (`feature/ir-ampli`) ; V2,
  V3, V5, V6 (`feature/veille-auto`) — `docs/CAHIER_DE_TESTS.md`.
- Nouveaux pièges : IRremote sur D3 et durée de la boucle de porteuse
  (`docs/codex/09_PIEGES.md`) ; blocs de commandes collés ensemble
  (`05_BUILD_AND_TEST.md`, délai de test).

Reprise : `docs/START_HERE.md`, branche `feature/veille-auto`.
