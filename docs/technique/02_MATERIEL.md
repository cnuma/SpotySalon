# 02 — Matériel

Description du boîtier tel qu'il est câblé. Les relevés datés, les essais
et les sources de chaque valeur sont dans `docs/codex/00_CONTEXT.md` § 2,
qui fait foi ; ce qui n'y est pas confirmé est marqué « à confirmer ».

## Vue du boîtier

![Face avant](../images/boitier-face-avant.jpg)

Face avant, de gauche à droite : bouton M/A, écran LCD 16×2, un voyant,
le bouton de l'encodeur, puis BP1 à BP5.

![Intérieur du boîtier](../images/boitier-interieur.jpg)

Intérieur, face avant à gauche. Colonne de gauche, de haut en bas : module
de l'écran, hub USB, Raspberry Pi 3B, nappe grise vers la carte d'interface
(bleue : Arduino Nano, porte-fusibles transparents, connecteurs des
boutons). À droite : DAC, bloc d'alimentation, connecteurs et entrée
secteur à l'arrière. Un câble réseau relie le Pi à une prise de la face
arrière (vu sur photo ; liaison réellement utilisée à confirmer, T28).

## Composants

| Élément | Modèle | Rôle |
|---|---|---|
| Ordinateur | Raspberry Pi 3B | lecture Spotify, écran, logique veille / marche |
| Alimentation | Mean Well 5 V 5 A, sortie réglée à 5,18 V | tout le boîtier |
| Carte d'interface | « cNuma 2022/03 », faite par le propriétaire (schéma EasyEDA « Volumio », rév. 1.0 du 21 mars 2022) | répartition de l'alimentation, Nano, ponts des boutons, connecteurs |
| Microcontrôleur | Arduino Nano, clone CH340, **ATmega168** (chargeur 19200 bauds) | alimentation du Pi, LED des boutons, infrarouge |
| Hub USB | Waveshare USB-HUB-4U, alimenté par le Mean Well | ports USB du DAC |
| DAC | Topping, carte ALSA « D10s » (D10s probable), USB | sortie audio vers l'ampli |
| Écran | LCD 16×2 HD44780, interface I2C PCF8574, adresse `0x27` | affichage |
| Face avant | 6 boutons lumineux : M/A puis BP1 à BP5, de gauche à droite | M/A : veille / marche ; BP2 à BP4 : réveil et radios en direct (D-18, D-28) ; BP1 et BP5 non lus |
| Encodeur | rotatif avec bouton, câblé | non utilisé (D-06) |
| Émetteur infrarouge | petite carte : diode 940 nm, transistor 2N4401 | télécommande de l'ampli (D-13) |
| Ampli | Harman Kardon AVR 235, entrée VID3 ; récepteur infrarouge en haut à gauche de la zone d'affichage (repère 32 du manuel) | hors boîtier |

## Alimentation

```mermaid
flowchart LR
    mw[Mean Well<br/>5,18 V] --> j1[J1<br/>carte d'interface]
    mw --> hub[Hub USB] --> dac[DAC]
    j1 --> f1[F1 1 A] --> p5[réseau +5V<br/>Nano, LED des boutons,<br/>carte infrarouge]
    j1 --> f2[F2 3 A] --> q9[IRF4905 Q9]
    q9 --> pi5[5V Raspberry<br/>Pi broches 2 et 4,<br/>LCD]
    nano[Nano D2] --> q7[2N7000 Q7] -- grille à la masse :<br/>Pi alimenté --> q9
```

- Le Nano est alimenté dès que le secteur arrive ; il ferme l'IRF4905 à la
  fin de son chenillard, environ 3 s plus tard (le faire plus tôt le
  bloque : `docs/codex/09_PIEGES.md`).
- Le Pi est alimenté par la nappe de 40 fils sur son connecteur GPIO, pas
  par son micro-USB : sa protection d'entrée est donc contournée, et les
  fusibles de la carte en tiennent lieu.
- Le Nano coupe le Pi sans arrêt du système (D2 à 0, ou Nano qui
  redémarre) : la carte SD est en lecture seule en usage normal (D-09, R8,
  R9).
- La tension arrive au Pi après fusible, transistor et nappe : moins que
  les 5,18 V mesurés au bloc (chute non mesurée, T08).

## Carte d'interface

![Carte d'interface et bloc d'alimentation](../images/carte-interface.jpg)

Carte d'interface (en haut : Arduino Nano, porte-fusibles, connecteurs des
faisceaux) et bloc d'alimentation (en bas).

Liaisons d'après le schéma du 21 mars 2022 (conformité de la carte réelle
à confirmer).

| Repère | Liaison |
|---|---|
| J1 | entrée de l'alimentation ; F1 1 A vers « +5V », F2 3 A vers l'IRF4905 |
| Q7, Q9, R7 | Nano D2 → grille du 2N7000 Q7 ; Q7 passant tire la grille de l'IRF4905 (Q9) à la masse, sinon R7 10 k la tient à +5V : Pi éteint |
| JP1 (6 boutons) | chaque ligne va à une entrée du Nano et, par 10 k puis 20 k vers la masse, au Pi (point milieu) ; l'autre côté des boutons est le +5V (mesuré : 1023/1023 sur le Nano à l'appui) |
| J3 (LED des boutons, 8 broches) | J3-1 à J3-6 : drains des 2N7000 Q1 à Q6, grilles sur D3, D5, D6, D9, D10, D11 (MLI du Nano), 10 k vers la masse ; J3-7 : +5V (commun des LED) ; J3-8 : 3V3 du Nano |
| J2 (encodeur) | J2-1, 2, 3 → GPIO23, 24, 25, chacune avec 10 k vers le 3,3 V du Pi ; J2-4 masse ; J2-5 non reliée |
| J4 (LCD) | J4-1 5V Raspberry, J4-2 masse, J4-3 SDA (GPIO2), J4-4 SCL (GPIO3) |

### Pont des boutons

Bouton appuyé, la ligne JP1 est à +5V : le Nano lit 1023/1023 ; le Pi lit
5 × 20 / (10 + 20) = 3,33 V, soit 3,45 V avec 5,18 V (calcul). C'est un peu
plus que 3,3 V, mais sous le seuil des diodes de protection (environ
3,6 V), et la résistance de 10 k limite le courant. Bouton relâché : 0 V
des deux côtés.

Le même pont sert de liaison du Pi vers le Nano (D-10) : si le Pi met sa
broche en sortie à 3,3 V, l'entrée du Nano monte vers 650/1023, niveau
qu'aucun appui ne produit. Un appui simultané fait passer au plus 0,5 mA
dans la sortie du Pi. Détail du protocole : `nano/README.md`.

## Face avant

![Câblage de la face avant](../images/boitier-cablage-face-avant.jpg)

Arrière de la face avant : les cinq boutons BP1 à BP5 (en haut à gauche),
l'encodeur et le module de l'écran (en haut à droite), le faisceau vers la
carte d'interface.

| Bouton | Ligne | Entrée du Nano | GPIO du Pi | LED (sortie du Nano, J3) | Usage |
|---|---|---|---|---|---|
| M/A | JP1-1 | A0 | 17 | D11 (J3-6) | veille / marche, lu par le Pi |
| BP1 | JP1-6 | A7 | 11 | D3 (J3-1) | liaison Pi → Nano ; non lu (D-17) |
| BP2 | JP1-5 | A6 | 9 | D5 (J3-2) | lu par le Pi : réveil, radio de la station réglée, surbrillance tant qu'elle joue (D-18, D-21) |
| BP3 | JP1-4 | A3 | 10 | D6 (J3-3) | idem |
| BP4 | JP1-3 | A2 | 22 | D9 (J3-4) | idem |
| BP5 | JP1-2 | A1 | 27 | D10 (J3-5) | **en défaut** : LED éteinte, ligne parasitée sans appui (T21) |

Le programme du Nano ne lit aucun bouton : il ne lit que A7 (la liaison).

## Raspberry Pi : broches utilisées

Numéros de broche physique : brochage standard du connecteur 40 broches du
Pi 3B.

| GPIO | Broche | Usage | Propriétaire |
|---|---|---|---|
| 2 (SDA), 3 (SCL) | 3, 5 | I2C bus 1 : LCD | `lcd-watcher` |
| 17 | 11 | bouton M/A (entrée, appui = 1) | `facade.py` |
| 11 | 23 | liaison vers le Nano (entrée au repos, sortie le temps d'une trame) ; aussi BP1 | `facade.py` |
| 9, 10, 22 | 21, 19, 15 | boutons BP2, BP3, BP4 (entrées, appui = 1) | `facade.py` (D-18) |
| 27 | 13 | bouton BP5 (en défaut) | aucun (T21) |
| 23, 24 | 16, 18 | encodeur, voies A et B | aucun (D-06) |
| 25 | 22 | bouton de l'encodeur | aucun (D-06) |
| 5V | 2, 4 | alimentation du Pi depuis la carte | — |

Les niveaux au repos sont fixés par la carte : ponts 10 k / 20 k vers la
masse pour les boutons, 10 k vers le 3,3 V pour l'encodeur.

**Conséquence :** SPI0 (GPIO9, 10, 11) est pris par les boutons. Il est
désactivé (`dtparam=spi=on` commenté dans `config.txt`, aucun
`/dev/spidev`) et ne doit pas être activé (D-18) ; un écran SPI devra
passer par SPI1 (T13). Liste des broches libres : `06_EVOLUTION.md`.

## Arduino Nano : broches utilisées

| Broche | Usage |
|---|---|
| D2 | alimentation du Pi (1 = alimenté), par Q7 et l'IRF4905 |
| D3, D5, D6, D9, D10, D11 | LED des boutons BP1, BP2, BP3, BP4, BP5, M/A (MLI, par Q1 à Q6) |
| D4 | émetteur infrarouge (porteuse 38 kHz produite par le programme) |
| D7 | liaison filaire vers la prise « Remote IR Input » de l'ampli, même code sans porteuse, par 220 Ω (v1.11, T31, D-23 ; abandonnée, D-27 : sans effet tant que rien n'y est branché) |
| A7 | liaison depuis le Pi (ligne de BP1), entrée analogique seulement |
| A0 à A3, A6 | lignes des boutons M/A, BP5, BP4, BP3, BP2 : câblées, non lues |
| D0, D1 | port série par USB (115200 bauds) : journal et commandes de test |

Le port USB du Nano sert au téléversement depuis le PC ; ouvrir le port
série avec DTR redémarre le Nano, donc coupe le Pi (R9).

## Émetteur infrarouge

![Schéma et câblage de l'émetteur infrarouge](../images/ir_ampli_cablage.svg)

- Montage de l'émetteur de HAPanel (`cnuma/HAPanel`, validé au banc),
  alimenté en 5 V par le +5V de la carte d'interface (le 3,3 V du Nano,
  fourni par le CH340, est trop faible).
- R1 68 Ω : environ 53 mA de crête dans la diode (calcul, non mesuré) ; si
  la portée manque, deux 100 Ω en parallèle (environ 73 mA).
- Seconde diode D1′, déportée près de l'ampli (T30, posée le 20 déc. 2026,
  efficace selon le propriétaire ; tensions de I10 non relevées) : seconde branche identique en parallèle, R1′ 68 Ω depuis le +5V,
  D1′, cathode sur le collecteur du 2N4401 (même point que D1). Environ
  106 mA de crête dans le transistor (600 mA au plus ; 4,3 mA de base
  suffisent à le saturer), calcul non mesuré. R1′ côté boîtier, câble à 2 fils
  torsadés jusqu'à D1′. L'ampli est au-dessus du boîtier : D1 ne l'atteint
  que par reflet (pertes), d'où D1′, à placer à quelques centimètres de la
  fenêtre infrarouge de l'ampli et pointée vers elle : de préférence collée
  sur la façade à 1 ou 2 cm de la fenêtre (en haut à gauche de la zone
  d'affichage), car la fenêtre est trop haute pour être bien visée depuis
  dessous l'ampli. Jamais deux diodes sur une seule résistance : celle
  dont le seuil est le plus bas prendrait presque tout le courant.
- R3 10 kΩ garde la diode éteinte pendant le démarrage du Nano.
- Connecteur à 3 broches, vu côté composants : GND – D4 – +5V.

![Diode déportée D1′ : ajout sur la carte et pose sur l'ampli](../images/ir_diode_deportee.svg)

### Liaison filaire vers l'ampli (T31, D-23, abandonnée)

Abandonnée le 20 déc. 2026 (D-27) : la prise « Remote IR Input » de cet
AVR 235 est hors service ; l'ampli est commandé par la seconde LED D1′
(T30). Montage décrit pour mémoire, connectique encore en place.

![Liaison filaire du Nano vers la prise Remote IR Input de l'ampli](../images/ir_filaire.svg)

- L'AVR 235 a, à l'arrière, une prise « Remote IR Input » (repère 3, jack
  3,5 mm, signal sur la pointe, masse sur le corps), prévue pour un
  récepteur infrarouge externe ou la sortie IR d'un autre appareil Harman
  Kardon. Le capteur de façade reste actif (souvenir du propriétaire de la
  documentation Harman Kardon, à confirmer au test L1).
- Câblage : D7 du Nano → résistance 220 Ω → pointe ; GND du Nano → corps ;
  câble blindé, fiche mono. Ne pas utiliser la prise « OUT » (repère 4).
- La résistance n'est pas indispensable au signal (l'entrée de l'ampli en a
  déjà une, selon un montage publié sur l'AVR 320), mais elle est à poser :
  elle limite à 23 mA le courant d'un court-circuit de la pointe à la masse
  (40 mA au plus par broche) et le courant renvoyé vers le Nano si l'ampli
  est sous tension boîtier coupé. 150 à 470 Ω conviennent.
- Signal : le même code NEC que D4, sans porteuse ; 5 V pendant les salves,
  0 V au repos (réglage f1, par défaut) ; f2 inverse le sens, f0 coupe la
  sortie (`nano/README.md`). Format attendu par l'AVR 235 non documenté :
  f1 vient d'un montage qui fonctionne sur l'AVR 320 (test L2).
- La tresse du câble relie la masse du boîtier à celle de l'ampli, déjà
  reliées par le câble audio du DAC : vérifier l'absence de ronflement (L4).

## Audio et écran

![DAC et face arrière](../images/boitier-dac-arriere.jpg)

![Module I2C de l'écran](../images/lcd-module-i2c.jpg)

Module I2C (PCF8574) au dos de l'écran, avec son potentiomètre de
contraste (bleu). Ses résistances de tirage restent à vérifier (T28).

- **DAC :** carte ALSA n° 1, S32_LE seulement (44,1 à 384 kHz) ; mixeur
  matériel `'D10s '` (mono, 0 à 127) non utilisé, au maximum ; ouvert à
  44,1 kHz par le mélangeur `dmix` d'`/etc/asound.conf`, que partagent
  Spotify et les radios (D-20). Branché sur le hub :
  à confirmer.
- **LCD :** alimenté en 5 V par J4. S'il porte ses propres résistances de
  tirage, le module I2C peut tirer SDA et SCL au-dessus de 3,3 V (à
  vérifier, P6). Le PCF8574 démarre rétroéclairage allumé, jusqu'à ce que
  le Pi l'éteigne (quelques secondes après une mise sous tension, D-12).

## Points à confirmer

Relevés regroupés dans T28.

| Point | Où le noter |
|---|---|
| Conformité de la carte réelle au schéma de 2022 | `00_CONTEXT.md` § 2 |
| DAC branché sur le hub | `00_CONTEXT.md` § 2 |
| Tension reçue par le Pi (après fusible, transistor, nappe) | T08 |
| Résistances de tirage du module I2C du LCD | `00_CONTEXT.md` § 2 |
| Liaison réseau du Pi : câble Ethernet vers la face arrière, ou Wi-Fi | `00_CONTEXT.md` § 2 |
| LED de BP5 allumée sur la photo de face, alors que BP5 est en défaut | T21 |
| Réparation de BP5 | T21 |

## Schémas et photos

Les photos sont relues avant publication (dépôt public, G9), sans
métadonnées, réduites à 1 200 pixels. Elles datent du 18 déc. 2026 ou
avant (date de prise non conservée).

| Image | Fichier |
|---|---|
| Face avant | `boitier-face-avant.jpg` |
| Intérieur du boîtier | `boitier-interieur.jpg` |
| Carte d'interface et bloc d'alimentation | `carte-interface.jpg` |
| Arrière de la face avant | `boitier-cablage-face-avant.jpg` |
| DAC et face arrière | `boitier-dac-arriere.jpg` |
| Module I2C de l'écran | `lcd-module-i2c.jpg` |
| Émetteur infrarouge, schéma et câblage | `ir_ampli_cablage.svg` |
| Diode infrarouge déportée D1′ (T30) : ajout sur la carte, pose sur l'ampli | `ir_diode_deportee.svg` |
| Liaison filaire vers la prise Remote IR Input de l'ampli (T31) | `ir_filaire.svg` |
| Schéma EasyEDA de la carte d'interface (21 mars 2022) | attendu |
