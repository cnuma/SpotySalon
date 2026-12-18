# TODO — SpotySalon

Liste unique du reste à faire (G14).

- **Ordre :** la colonne « Ordre » dit quoi faire d'abord ; elle suit les
  dépendances (décider avant de coder, le matériel avant le code). Un changement
  d'ordre se décide avec le propriétaire.
- **Numéro :** la colonne « N° » identifie le sujet (`T01`, `T02`…). Il ne change
  jamais et n'est jamais réattribué (prochain : `T30` ; `T26` non attribué). Les documents citent ce
  numéro, jamais l'ordre.
- **Tests :** ils sont dans `docs/CAHIER_DE_TESTS.md` (G13).
- **Fini :** une ligne terminée passe dans l'historique, en bas, avec sa date.

## À faire, par priorité

| Ordre | N° | Demandé le | Sujet | Dépend de | Branche | Pourquoi à cette place |
|---|---|---|---|---|---|---|
| 1 | T25 | 18 déc. 2026 | Référentiel technique dans `docs/technique/` (Markdown) : architecture, matériel et schémas, fiche par composant, fonctionnement, exploitation, guide d'évolution ; décrit `main`, renvoie aux documents de référence (G14) ; lecteurs : le propriétaire plus tard et un autre développeur. Schémas et photos échangés à verser dans `docs/images/` | — | `docs/referentiel-technique` | Demandé par le propriétaire le 18 déc. 2026, avant d'autres évolutions ; veille automatique (T24, 1.12.0) et décisions D-15 à D-17 intégrées. |
| 2 | T27 | 18 déc. 2026 | Réinstallation complète écrite et vérifiée : les étapes « à écrire » de `docs/technique/05_EXPLOITATION.md` (Raspberry Pi OS, nom d'hôte et utilisateur, I2C et groupes, paquet Raspotify, `/opt/lcd-venv`, `python3-libgpiod`), à partir d'un relevé en lecture seule sur le Pi (paquets installés, `config.txt`, groupes, environnement Python) ; décider d'une sauvegarde de la carte SD (image complète ou non) | — | — | Remonté par T25 : aujourd'hui, une carte SD perdue obligerait à reconstituer ces étapes de mémoire. Remonté juste après T25 par le propriétaire le 18 déc. 2026 : seul filet si la carte SD lâche, à faire avant T13 et T17. |
| 3 | T08 | 17 déc. 2026 | Alimentation : `vcgencmd get_throttled` après plusieurs jours de lecture, noté dans `00_CONTEXT.md` § 2 | — | — | Problème d'alimentation passé ; sous-tension relevée pendant un démarrage le 17 déc. (`0x50000`) : chercher la cause (câble, connexion, tension du bloc) et relire `journalctl -k \| grep -i voltage` après plusieurs jours. |
| 4 | T09 | 17 déc. 2026 | Ménage : `lcd_daemon.py`, `lcd-marquee.py`, `lcd-daemon.service`, `/usr/local/bin/librespot` 0.7.1 (DT1) — supprimer ou archiver, avec accord | T03 | `chore/menage` | Seulement une fois le reste stable. |
| 5 | T13 | 17 déc. 2026 | Écran avec pochette (`COVERS` de librespot) à la place du LCD 16×2 ; la couleur est un plus, pas une obligation (propriétaire, 17 déc. 2026). Candidat : module OLED 2,80" 256×64 SSD1322, 16 niveaux de gris, connecteur 16 broches, mode choisi par résistances de 0 Ω (4SPI = R5 + R8 ; 3SPI = R5 + R7 ; 80XX = R6 + R8 ; 68XX = R6 + R7), haute tension fabriquée sur le module ; mode actuel 80XX parallèle (R6 et R8 posées, R5 et R7 vides : photo du propriétaire, 17 déc. 2026), passage en 4SPI en déplaçant la résistance de R6 sur R5. À vérifier avant câblage : brochage des 16 broches, tension d'alimentation (P6), SPI0 pris par les boutons 4 à 6, passer par SPI1 (schéma du 21 mars 2022, `00_CONTEXT.md` § 2), marquage de l'écran de repos (D-08), dimensions de la face avant, bibliothèque `luma.oled` à installer protection ouverte. Écarté : dalle 2,86" 376×960 ST7701S « SPI+RGB » (sortie DPI, environ 23 fils, broches I2C prises, séquence d'initialisation du vendeur manquante). Préférer HDMI ou DSI | vérifications du candidat SSD1322 | — | Le propriétaire a un SSD1322 sous la main. Prochaines étapes, dans l'ordre : 1) nom des 16 broches (face avant ou notice du vendeur), qui confirme tension et broches CS, DC, RES ; 2) seulement ensuite, déplacer la résistance de R6 sur R5 (4SPI) ; 3) choisir les broches SPI et DC/RST sur le Pi. Mis en attente le 18 déc. 2026 : le propriétaire traite un autre sujet d'abord. |
| 6 | T19 | 18 déc. 2026 | Lancer une « radio » Spotify (ou une liste de lecture) par un simple appui sur un bouton | T17 (fait) | — | Librespot n'a aucune commande locale (pas de MPRIS, `00_CONTEXT.md` § 3) : passer probablement par l'API web de Spotify (jeton, compte Premium), à étudier ; nouvelle surface réseau et secret à garder hors du dépôt (G9). |
| 7 | T20 | 18 déc. 2026 | Écouter des radios en direct par leur flux internet (par exemple France Inter, France Culture), lancées par BP2 à BP4 (D-17) ; Spotify prioritaire (appui radio refusé pendant une lecture Spotify, radio arrêtée quand Spotify démarre) ; volume par la page web, puis par l'encodeur une fois validé ; l'écran affiche la station demandée par le bouton (nom saisi sur la page) et, si le flux le fournit, le titre en cours (métadonnées ICY `StreamTitle`), demandé par le propriétaire le 18 déc. 2026 | T17 (fait), T18 (fait) | — | Second lecteur sur le Pi : partage du DAC `hw:1,0` avec librespot (`dmix` envisagé, P2), station sur l'écran, passage en marche et veille automatique. |
| 8 | T21 | 18 déc. 2026 | BP5 (JP1-2) : défaut de connectique connu du propriétaire ; LED (D10, J3-5) éteinte, ligne parasitée sans appui (`00_CONTEXT.md` § 2) | — | — | Pas bloquant (propriétaire) ; à réparer avant que le Pi lise les boutons (T17), sinon BP5 se déclencherait seul. |
| 9 | T22 | 18 déc. 2026 | DJ de Spotify : la lecture s'arrête au changement de morceau avec librespot 0.8.0 (`09_PIEGES.md`) ; voir si une version plus récente de Raspotify / librespot le prend en charge | — | — | Gêne d'usage, contournable (playlist ordinaire) ; mise à jour de Raspotify protection ouverte, à décider avec le propriétaire |
| 10 | T28 | 18 déc. 2026 | Relevés sur le boîtier : conformité de la carte d'interface au schéma de 2022 ; modèle de l'ampli ; DAC branché sur le hub ; résistances de tirage du module I2C du LCD (P6) ; console série sur GPIO14/15 ; accès réel aux GPIO libres depuis la carte d'interface ; durée du démarrage du Pi jusqu'à la première trame | — | — | Remonté par T25 (`02_MATERIEL.md`, `04_FONCTIONNEMENT.md`, `06_EVOLUTION.md`, « à confirmer ») ; à faire avant de câbler une évolution (T13, T17). Résultats dans `00_CONTEXT.md` § 2 et le référentiel. |
| 11 | T29 | 18 déc. 2026 | Corrections : phrase sur D3 et la porteuse infrarouge de `nano/README.md`, ambiguë ; le hook écrit encore `lcd_cache.txt`, que plus rien ne lit (avec le ménage T09) | — | — | Remonté par T25 ; petites corrections, sans effet sur le fonctionnement. |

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
| 18 déc. 2026 | T16 | Nouveau programme du Nano et face avant veille / marche (D-10 à D-12) : Pi alimenté par le Nano à la mise sous tension, M/A fait passer de veille (écran noir, M/A qui respire) à marche ; `facade.py` v1.0, `lcd-watcher` v1.5, `lcd-splash` v1.2 ; Nano d'origine (ATmega168) reprogrammé, `nano/spotysalon-nano` v1.9 (vague douce pendant le démarrage du Pi, fin à 100 % puis extinction vers la gauche) ; tests F1 à F14 OK, fusionnée dans `main` en 1.10.0 |
| 18 déc. 2026 | T23 | Ampli Harman Kardon commandé par infrarouge depuis le Nano (D-13) : allumé et mis sur VID3 au passage en marche, éteint au retour en veille ; Nano v1.10, LED infrarouge sur D4 (montage de HAPanel en 5 V) ; tests I1 à I9 OK, fusionnée dans `main` en 1.11.0 |
| 18 déc. 2026 | T24 | Veille automatique après 15 min sans lecture (pause, arrêt, librespot absent), ampli éteint par le Nano (D-14) ; `facade.py` v1.1 ; tests V1, V3 à V5 OK, V6 validé sur PC, V2 facultatif ; fusionnée dans `main` en 1.12.0 |
| 18 déc. 2026 | T17 | Boutons BP2 à BP4 lus par `facade.py` v1.2 (D-18) : un appui réveille le boîtier et l'ampli, met la LED du bouton en surbrillance et s'inscrit dans `/run/spotysalon/bouton` pour les radios (T20) ; tests B1 à B7 et B9 OK, B8 à l'usage ; fusionnée dans `main` en 1.13.0 |
| 18 déc. 2026 | T18 | Page de réglage `http://raspotify.local` (D-15, D-16, D-19) : délai de veille de 5 à 120 min ou « jamais », stations de BP2 à BP4, volume de la radio ; réglages écrits sur la couche réelle de la carte protection active ; `reglages.py` v1.0, `facade.py` v1.3 ; tests W1 à W12 OK ; fusionnée dans `main` en 1.14.0 |
