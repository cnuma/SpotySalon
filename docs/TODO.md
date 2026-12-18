# TODO — SpotySalon

Liste unique du reste à faire (G14).

- **Ordre :** la colonne « Ordre » dit quoi faire d'abord ; elle suit les
  dépendances (décider avant de coder, le matériel avant le code). Un changement
  d'ordre se décide avec le propriétaire.
- **Numéro :** la colonne « N° » identifie le sujet (`T01`, `T02`…). Il ne change
  jamais et n'est jamais réattribué (prochain : `T23`). Les documents citent ce
  numéro, jamais l'ordre.
- **Tests :** ils sont dans `docs/CAHIER_DE_TESTS.md` (G13).
- **Fini :** une ligne terminée passe dans l'historique, en bas, avec sa date.

## À faire, par priorité

| Ordre | N° | Demandé le | Sujet | Dépend de | Branche | Pourquoi à cette place |
|---|---|---|---|---|---|---|
| 1 | T16 | 18 déc. 2026 | Nouveau programme du Nano (réécriture complète ; le code actuel n'est pas retrouvé, absent de `cnuma/volumioCase`) : le Pi démarre en même temps que le Nano, à la mise sous tension ; le bouton marche/arrêt ne coupe plus le Pi mais fait passer de veille (écran noir, LED du bouton qui « respire ») à marche et inversement ; Spotify est ainsi disponible sans attendre le démarrage du Pi. Aujourd'hui : seul le Nano est alimenté au démarrage, sa LED marche/arrêt respire, l'appui rend l'IRF4905 passant (D2 → Q7) et le Pi démarre. Principe accepté le 18 déc. 2026 (D-10) : le Pi tient l'état et l'envoie au Nano en codes sur la ligne d'un bouton. Relevé du 18 déc. 2026 : commun des boutons au +5V, M/A sur JP1-1 (A0, GPIO17), sa LED sur D11 (`00_CONTEXT.md` § 2). Réponses du 18 déc. 2026 dans D-10 et D-11 (écran noir en veille). Fait : programme du Nano v1.1 (`nano/`, protocole dans `nano/README.md`), téléversé et testé par le port série (états, sans le Pi) ; Pi alimenté par le Nano au démarrage (18 déc. 2026, second Nano 328). Nano d'origine (168) remis en place avec la v1.1 : les clones 328 ne démarraient pas seuls à la mise sous tension (ancien chargeur). Service du Pi écrit (`facade.py`, `lcd-watcher` v1.5, `lcd-splash` v1.2, D-12), testé sur le PC (F1, déploiement simulé). Déployé le 18 déc. 2026 depuis `feature/nano-veille` ; Nano 168 en v1.5. Tests F1 à F6 OK (F3 à refaire câble USB débranché). Reste : F7 à F12, état de la protection lecture seule après le déploiement à vérifier, puis fusion dans `main` (accord du propriétaire). Nano d'origine (ATmega168) sauvegardé (`nano/origine/`) et remplacé par un clone CH340 à ATmega328P, ancien chargeur ; IDE Arduino sur le PC ; programme dans `nano/` | réponses du propriétaire | `feature/nano-veille` | Sujet présenté par le propriétaire le 18 déc. 2026, traité en premier. |
| 2 | T08 | 17 déc. 2026 | Alimentation : `vcgencmd get_throttled` après plusieurs jours de lecture, noté dans `00_CONTEXT.md` § 2 | — | — | Problème d'alimentation passé ; sous-tension relevée pendant un démarrage le 17 déc. (`0x50000`) : chercher la cause (câble, connexion, tension du bloc) et relire `journalctl -k \| grep -i voltage` après plusieurs jours. |
| 3 | T09 | 17 déc. 2026 | Ménage : `lcd_daemon.py`, `lcd-marquee.py`, `lcd-daemon.service`, `/usr/local/bin/librespot` 0.7.1 (DT1) — supprimer ou archiver, avec accord | T03 | `chore/menage` | Seulement une fois le reste stable. |
| 4 | T13 | 17 déc. 2026 | Écran avec pochette (`COVERS` de librespot) à la place du LCD 16×2 ; la couleur est un plus, pas une obligation (propriétaire, 17 déc. 2026). Candidat : module OLED 2,80" 256×64 SSD1322, 16 niveaux de gris, connecteur 16 broches, mode choisi par résistances de 0 Ω (4SPI = R5 + R8 ; 3SPI = R5 + R7 ; 80XX = R6 + R8 ; 68XX = R6 + R7), haute tension fabriquée sur le module ; mode actuel 80XX parallèle (R6 et R8 posées, R5 et R7 vides : photo du propriétaire, 17 déc. 2026), passage en 4SPI en déplaçant la résistance de R6 sur R5. À vérifier avant câblage : brochage des 16 broches, tension d'alimentation (P6), SPI0 pris par les boutons 4 à 6, passer par SPI1 (schéma du 21 mars 2022, `00_CONTEXT.md` § 2), marquage de l'écran de repos (D-08), dimensions de la face avant, bibliothèque `luma.oled` à installer protection ouverte. Écarté : dalle 2,86" 376×960 ST7701S « SPI+RGB » (sortie DPI, environ 23 fils, broches I2C prises, séquence d'initialisation du vendeur manquante). Préférer HDMI ou DSI | vérifications du candidat SSD1322 | — | Le propriétaire a un SSD1322 sous la main. Prochaines étapes, dans l'ordre : 1) nom des 16 broches (face avant ou notice du vendeur), qui confirme tension et broches CS, DC, RES ; 2) seulement ensuite, déplacer la résistance de R6 sur R5 (4SPI) ; 3) choisir les broches SPI et DC/RST sur le Pi. Mis en attente le 18 déc. 2026 : le propriétaire traite un autre sujet d'abord. |
| 5 | T17 | 18 déc. 2026 | Service des boutons sur le Pi : lecture des 6 boutons de la face avant (GPIO17, 27, 22, 10, 9, 11, à travers les ponts 10 k / 20 k : schéma du 21 mars 2022) et lancement d'une action configurable par bouton. Les boutons ne servent plus depuis Volumio, qui proposait des actions sur les GPIO | T16 (le bouton marche/arrêt en fait partie) | — | Socle commun de T18, T19 et T20. Ajouté pour ordonner les demandes du propriétaire, à confirmer. |
| 6 | T18 | 18 déc. 2026 | Interface web sur le Pi pour choisir l'action de chaque bouton | T17 | — | Nouvelle surface réseau : ligne au registre `08_RISKS_AND_DEBT.md` avant fusion ; réglages à garder malgré la carte SD en lecture seule (D-09). |
| 7 | T19 | 18 déc. 2026 | Lancer une « radio » Spotify (ou une liste de lecture) par un simple appui sur un bouton | T17 | — | Librespot n'a aucune commande locale (pas de MPRIS, `00_CONTEXT.md` § 3) : passer probablement par l'API web de Spotify (jeton, compte Premium), à étudier ; nouvelle surface réseau et secret à garder hors du dépôt (G9). |
| 8 | T20 | 18 déc. 2026 | Écouter des radios en direct par leur flux internet (par exemple France Inter, France Culture), lancées par un bouton | T17 | — | Il faut un second lecteur sur le Pi : partage du DAC `hw:1,0` avec librespot à résoudre (P2), affichage de la station sur l'écran. |
| 9 | T21 | 18 déc. 2026 | BP5 (JP1-2) : défaut de connectique connu du propriétaire ; LED (D10, J3-5) éteinte, ligne parasitée sans appui (`00_CONTEXT.md` § 2) | — | — | Pas bloquant (propriétaire) ; à réparer avant que le Pi lise les boutons (T17), sinon BP5 se déclencherait seul. |
| 10 | T22 | 18 déc. 2026 | DJ de Spotify : la lecture s'arrête au changement de morceau avec librespot 0.8.0 (`09_PIEGES.md`) ; voir si une version plus récente de Raspotify / librespot le prend en charge | — | — | Gêne d'usage, contournable (playlist ordinaire) ; mise à jour de Raspotify protection ouverte, à décider avec le propriétaire |

## Historique

| Date | N° | Sujet |
|---|---|---|
| 17 déc. 2026 | T01 | Dépôt initial et socle de méthode repris de HATic (D-04) |
| 17 déc. 2026 | T02 | Commit « état trouvé » : fichiers du Pi d'avant la remise en service, sous `rootfs/` |
| 17 déc. 2026 | T03 | Remise en service de l'écran (hook v1.4, `lcd-watcher.service`, `LIBRESPOT_ONEVENT`), tests A1 à A10 OK, fusionnée dans `main` en 1.5.0 |
| 17 déc. 2026 | T04 | Outils PC : `tools/check.ps1`, `tools/deploy.ps1` (+ `deploy-install.sh`), splash v1.1 avec version et commit ; tests D1 à D6 OK, fusionnée dans `main` en 1.7.0 |
| 17 déc. 2026 | T05 | Brochage de l'encodeur relevé : A/B GPIO23/24, bouton GPIO25 (`00_CONTEXT.md` § 2) |
| 17 déc. 2026 | T06 | Abandonné : encodeur non activé (D-06) |
| 17 déc. 2026 | T07 | Abandonné : encodeur non activé (D-06) |
| 17 déc. 2026 | T10 | Regroupé dans T12 (écran de repos, D-08) |
| 17 déc. 2026 | T14 | Regroupé dans T15 (carte SD en lecture seule, D-09) |
| 17 déc. 2026 | T12 | Écran de repos (D-08) : `SpotiPi - Salon` seul à l'arrêt, au démarrage et au redémarrage de Raspotify ; hook v1.5, watcher v1.4 ; tests A11 à A16 OK, fusionnée dans `main` en 1.6.0 |
| 17 déc. 2026 | T11 | `/tmp` en RAM par `tmp.mount` (copie de celui de systemd), plus aucun morceau écrit sur la carte SD ; tests S1 à S5 OK, fusionnée dans `main` en 1.8.0 |
| 17 déc. 2026 | T15 | Carte SD écrite seulement lors des mises à jour (D-09) : protection lecture seule de Raspberry Pi OS (surcouche en RAM, partition de démarrage en lecture seule, échange supprimé), `deploy-install.sh` v1.1 qui refuse d'installer protection active, audit des écritures ; tests S6 à S10 OK, fusionnée dans `main` en 1.9.0 ; S11 KO au 1er essai, OK au 2ᵉ depuis `main` (Pi en `v1.9.0 070f886`) |
