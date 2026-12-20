# 00 — Contexte

Établi à partir de l'inventaire du Pi du 17 décembre 2026 (commandes lancées
par le propriétaire). Ce fichier fait foi pour le matériel, les logiciels et
les fichiers installés ; les décisions sont dans `02_DECISIONS.md`.

## 1. Objectif et périmètre

- **Objectif :** écouter Spotify sur l'ampli hi-fi du salon, qui n'a pas de
  réseau, en pilotant la lecture depuis le téléphone (Spotify Connect).
- **Fonctions :** lecture Spotify Connect ; écran LCD (morceau, artiste,
  volume, temps restant, état). L'encodeur rotatif est câblé mais non activé
  (D-06) : volume et pause se règlent au téléphone.
- **Origine :** le même boîtier tournait sous Volumio (dépôt
  `cnuma/volumioCase`, 2021-2022, code Python 2 interrogeant l'API Volumio,
  obsolète).

## 2. Matériel

| Élément | Valeur | Source |
|---|---|---|
| Carte | Raspberry Pi 3B | propriétaire |
| Alimentation | Mean Well 5 A, sortie réglée à 5,18 V le 17 déc. 2026 (potentiomètre) ; alimente la carte d'interface et le hub USB | propriétaire |
| Carte d'interface | « cNuma 2022/03 », faite par le propriétaire : fusibles 1 A et 3 A (« Raspberry »), Arduino Nano, transistor IRF4905 ; alimente le Pi par une nappe de 40 fils sur le connecteur GPIO (pas par le micro-USB) | photo et propriétaire, 17 déc. 2026 ; schéma ci-dessous |
| Arduino Nano (sur la carte d'interface) | **depuis le 20 déc. 2026 : clone CH340 à ATmega328P, ancien chargeur** (57600 bauds, signature `1E 95 0F`), mis en place par le propriétaire à la place du 168 (lequel des clones essayés le 18 déc. n'est pas noté) ; il porte la v1.12 (`feature/nano-attente-heure`, téléversée le 20 déc. 2026), compilée pour `cpu=atmega328old` ; il démarre seul à froid depuis la reprise d'une soudure de la carte d'interface (20 déc. 2026, `09_PIEGES.md`). Le 168 retiré a probablement son chargeur abîmé par une restauration interrompue (`09_PIEGES.md`) : plus téléversable par USB sans réinscription du chargeur par un programmateur. Avant le 20 déc. : clone à puce CH340 (port série par USB), **ATmega168** (chargeur d'origine, 19200 bauds) : le Nano d'origine, remis en place par le propriétaire le 18 déc. 2026 et reprogrammé avec `nano/spotysalon-nano` (v1.2 à v1.9 ; v1.10, ampli par infrarouge, téléversée le 18 déc. 2026, T23, fusionnée dans `main` en 1.11.0) ; son programme d'origine n'y est plus, l'image est dans `nano/origine/`. Clones ATmega328P à ancien chargeur (57600 bauds, signature `1E 95 0F`) essayés le même jour, hors de la carte : le premier n'alimentait plus le Pi après le téléversement du programme v1.0 (D2 à 1 d'après le programme, Pi éteint ; Pi rallumé avec le Nano d'origine, donc chemin Q7 → IRF4905 → nappe bon), suspect (sortie D2), à ne pas réutiliser sans test ; le second ne démarre pas seul à la mise sous tension (F2). Le Nano pilote l'éclairage des boutons de la face avant (pour en décharger le Pi) et met le Pi sous tension par l'IRF4905 ; coupe l'alimentation du Pi brutalement, sans arrêt propre (R8). Source du programme d'origine non retrouvé (absent de `cnuma/volumioCase`), image sauvegardée dans `nano/origine/` : au démarrage, seul le Nano est alimenté, la LED du bouton marche/arrêt « respire », un appui met le Pi sous tension. Liaisons avec le Pi : voir « Carte d'interface » ci-dessous (le relevé du 17 déc. 2026, « transistors d'adaptation de tension », et le rétroéclairage du LCD fourni par le Nano ne sont pas confirmés par le schéma) | propriétaire, 17 et 18 déc. 2026 |
| Hub USB | Waveshare USB-HUB-4U, alimenté directement par le Mean Well | photo et propriétaire, 17 déc. 2026 |
| DAC | USB, Topping (logo sur la photo du 17 déc. 2026), carte ALSA n° 1 « D10s » : Topping D10s probable ; branché sur le hub à confirmer ; mixeur matériel `'D10s '` | `aplay -l`, `amixer -c 1 scontrols` |
| Sortie par défaut | `hw:1,0` (`/etc/asound.conf`) ; T20 (D-20) : mélangeur `dmix` à 44,1 kHz devant `hw:1,0`, partagé par librespot et la radio (à installer) | fichier |
| Volume matériel du DAC | réglage `'D10s '`, mono, 0 à 127, 1 dB par pas (127 = 0 dB, 0 = −127 dB), au maximum le 20 déc. 2026 ; sert au volume général de T38 (D-29). Au démarrage, `alsa-restore.service` (statique, actif) relit `/var/lib/alsa/asound.state` sur la carte (`D10s  Playback Volume` à 127, `dbmin -12700`) : protection active, un réglage fait en marche est perdu au redémarrage | `amixer -c 1 sget 'D10s '`, `asound.state`, 20 déc. 2026 |
| Écran | LCD 16×2 HD44780, interface I2C PCF8574, adresse `0x27`, bus 1 | `i2cdetect -y 1` |
| Ampli | Harman Kardon **AVR 235** (propriétaire, 19 déc. 2026), entrée VID3 pour le DAC ; récepteur infrarouge derrière la « Remote Sensor Window » (repère 32 du manuel), en haut à gauche de la zone d'affichage, à droite du logo AVR 235 ; télécommande infrarouge NEC, constructeur `80 70` : mise en marche `C03F`, VID3 `CE31`, arrêt `C03F` puis `9F60` | propriétaire, 18 déc. 2026 |
| LED infrarouge (T23, D-13) | petite carte en place sur D4 (I4 OK le 18 déc. 2026) : montage de l'émetteur de HAPanel (`cnuma/HAPanel`, `docs/INFRAROUGE.md`, validé au banc le 10 déc. 2026 : diode IR 940 nm, NPN 2N4401 (retenu, en stock ; pattes E, B, C de gauche à droite, face plate vers soi), R2 1 kΩ de D4 à la base, R3 10 kΩ de la base à la masse), mais alimenté par le **+5V** de la carte d'interface (le 3,3 V du Nano vient du CH340, trop faible) ; R1 = **68 Ω** (environ 53 mA de crête, le courant validé sur HAPanel ; calcul, non mesuré) ; si la portée manque, deux 100 Ω en parallèle (50 Ω, environ 73 mA) ; LED tournée vers la fenêtre infrarouge de l'ampli ; schéma et câblage : `docs/images/ir_ampli_cablage.svg` ; carte montée par le propriétaire le 18 déc. 2026, connecteur à 3 broches vu côté composants : GND – D4 – +5V ; l'ampli répond (tests I2 à I9, sauf I3). Essai sur table : AE2 à AE5 de HAPanel en 5 V, attendu environ 3,6 V aux bornes de R1 (68 Ω). Seconde diode D1′ près de l'ampli, retenue par le propriétaire le 18 déc. 2026 (T30, posée le 20 déc. 2026, l'ampli obéit bien (I11) ; tensions de I10 non relevées) : seconde branche R1′ 68 Ω + D1′ en parallèle sur le même collecteur, R1′ côté boîtier, câble à 2 fils torsadés ; environ 106 mA de crête dans le 2N4401 (calcul). Disposition (propriétaire, 19 déc. 2026) : l'ampli est posé au-dessus du boîtier, D1 ne l'atteint que par reflet sur une surface (pertes) ; D1′ est à coller sur la façade de l'ampli à 1 ou 2 cm de sa fenêtre infrarouge (repère 32), tournée vers elle ; schéma : `docs/images/ir_diode_deportee.svg` | propriétaire, 18 et 19 déc. 2026 |
| Liaison filaire vers l'ampli (T31, D-23) | ampli Harman Kardon **AVR 235** (propriétaire, 19 déc. 2026) ; face arrière : prise « Remote IR Input » (repère 3 du manuel, jack 3,5 mm) pour un récepteur externe ou la sortie IR d'un autre appareil Harman Kardon ; capteur de façade toujours actif avec une fiche branchée (souvenir du propriétaire de la documentation Harman Kardon, non vérifié). Câblage prévu : D7 du Nano → 220 Ω → pointe, GND → corps, câble blindé ; Nano v1.11 : même code NEC que D4 sans porteuse, 5 V pendant les salves (f1, d'après un montage publié sur l'AVR 320 : `github.com/jgartrel/arduino-nano-avr-controller`). Câblée le 20 déc. 2026, D7 contrôlée à la pointe (5 V au repos en f2). **Mesure de référence** (propriétaire, oscilloscope, 20 déc. 2026) : la sortie IR OUT d'un lecteur DVD Harman Kardon, à la réception de VID3, donne repos 0 V, impulsions à 4,8 V, sans porteuse, trame NEC d'environ 66 ms : c'est le format f1 ; D7 en f2 en donne l'image inversée, durées identiques. L'ampli n'a réagi ni en f1 ni en f2 au premier essai (L2). **Entrée hors service** (20 déc. 2026) : la sortie IR OUT du DVD branchée directement ne commande pas l'ampli, et rien ne sort de la prise IR OUT de l'ampli (repère 4) avec la télécommande ; liaison abandonnée (D-27), remplacée par une seconde LED sur la façade de l'ampli (T30), efficace selon le propriétaire | propriétaire, 19 déc. 2026 |
| Encodeur | rotatif + bouton poussoir, câblé ; brochage relevé le 17 déc. 2026 (ci-dessous) ; alimentation du module (broche « + » éventuelle, 3,3 V ou 5 V) à vérifier (P6) | propriétaire, `find-encoder-pins.sh` |

### Brochage GPIO

| GPIO | Usage | Source |
|---|---|---|
| 2 (SDA), 3 (SCL) | I2C bus 1 : écran | `i2cdetect` |
| 23, 24 | encodeur, voies A et B (laquelle est A : indifférent, le sens se règle dans le logiciel) | `find-encoder-pins.sh`, 17 déc. 2026 |
| 25 | bouton de l'encodeur (appui central) | idem, confirmé par le propriétaire |
| 17, 27, 22, 10, 9, 11 | boutons de la face avant JP1-1 à JP1-6, à travers les ponts 10 k / 20 k ; correspondance avec la face avant ci-dessous ; lus par `facade.py` : GPIO17 (M/A) et, depuis v1.2 (T17, D-18), GPIO9, 10, 22 (BP2 à BP4) ; GPIO11 porte la liaison vers le Nano ; GPIO27 (BP5, en défaut) non lu | schéma du 21 mars 2022, `diag-boutons` le 18 déc. 2026 |

Relevé du 17 déc. 2026, résistances de tirage internes activées : les trois
broches sont à 1 au repos et passent à 0 quand on tourne ou appuie (contacts
vers la masse, actifs à l'état bas). Sans tirage interne, leur niveau au repos
n'a pas été relevé : le service de l'encodeur doit activer le pull-up.

### Carte d'interface (schéma du 21 mars 2022)

Source : schéma EasyEDA « Volumio », feuille 1, rév. 1.0, du 21 mars 2022,
fourni par le propriétaire le 18 déc. 2026 (image hors dépôt). Conformité de
la carte réelle au schéma : à confirmer.

| Repère | Liaison |
|---|---|
| J1 (alimentation) | F1 1 A → réseau « +5V » (Nano, LED, R7) ; F2 3 A → IRF4905 (Q9) → « 5V Raspberry » (Pi broches 2 et 4, LCD J4-1) |
| Mise sous tension du Pi | Nano D2 → grille du 2N7000 Q7 ; Q7 passant tire la grille de l'IRF4905 à la masse (R7 10 k vers +5V sinon) : Pi alimenté. Aucune autre liaison Nano ↔ Pi que les lignes des boutons |
| JP1 (6 boutons) | JP1-n → entrée du Nano (A0, A1, A2, A3, A6, A7) et, par 10 k puis 20 k vers la masse, point lu par le Pi (GPIO17, 27, 22, 10, 9, 11) ; l'autre côté des boutons est hors schéma : +5V selon le propriétaire, à mesurer |
| J3 (LED des boutons, 8 broches) | J3-1 à 6 : drains des 2N7000 Q1 à Q6, grilles commandées par D3, D5, D6, D9, D10, D11 (les six sorties MLI du Nano), 10 k vers la masse ; J3-7 : +5V (commun des LED) ; J3-8 : 3V3 du Nano |
| J2 (encodeur) | J2-1, 2, 3 → GPIO23, 24, 25, chacune avec 10 k vers le 3,3 V du Pi (R22, R24, R20) ; J2-4 masse ; J2-5 non reliée |
| J4 (LCD) | J4-1 5V Raspberry, J4-2 masse, J4-3 SDA (GPIO2), J4-4 SCL (GPIO3) |

Pont des boutons, bouton appuyé si l'autre côté est au +5V : la ligne JP1 est
à +5V (le Nano lit environ 1023/1023) ; le Pi lit 5 × 20 / (10 + 20) =
3,33 V, soit 3,45 V avec 5,18 V (calcul, non mesuré), un peu au-dessus de
3,3 V mais sous le seuil de conduction des diodes de protection (environ
3,6 V), courant négligeable. Si le Pi pilote son point à 3,3 V, la ligne du
Nano monte à 3,3 V (environ 650/1023) ; un appui simultané fait passer au
plus 0,5 mA dans la sortie du Pi, limités par la résistance de 10 k.

Face avant, relevé du 18 déc. 2026 (`diag-boutons` v1.2, clone 328) : boutons
de gauche à droite, M/A puis BP1 à BP5 (noms du propriétaire).

| Bouton | Ligne | Nano | Pi | LED (sortie Nano, J3) |
|---|---|---|---|---|
| M/A | JP1-1 | A0 | GPIO17 | D11 (J3-6) |
| BP1 | JP1-6 | A7 | GPIO11 | D3 (J3-1) |
| BP2 | JP1-5 | A6 | GPIO9 | D5 (J3-2) |
| BP3 | JP1-4 | A3 | GPIO10 | D6 (J3-3) |
| BP4 | JP1-3 | A2 | GPIO22 | D9 (J3-4) |
| BP5 | JP1-2 | A1 | GPIO27 | D10 (J3-5) : ne s'allume pas |

LED de M/A et de BP5 corrigées le 18 déc. 2026 : le relevé du test des LED
les avait inversées (D10 notée M/A) ; vérifié en faisant clignoter D10 seule
(rien ne s'allume : c'est BP5, en défaut).

Un appui donne 1023/1023 sur l'entrée du Nano (5 258 mV d'après sa référence
interne, à 10 % près) : le commun des boutons est le +5V (mesure, confirme le
propriétaire). Défaut sur BP5 (connectique, connu du propriétaire, T21) : sa
LED ne s'allume pas et, sans appui, sa ligne reçoit des impulsions régulières
d'environ 3,3 V (environ 27 détections par seconde, fréquence réelle non
mesurée), qui montent à 5 V quand M/A est tenu : ligne mal tenue à la masse,
qui capte des parasites. Côté Pi (18 déc. 2026), rien ne pilote ces broches :
`pinctrl get` donne GPIO9, 10, 11, 17, 22 et 27 en entrée sans rappel, et
`config.txt` n'a aucune ligne qui les concerne ; le rappel interne vers la
masse sur GPIO27 (`pinctrl set 27 pd`) ne fait pas cesser les impulsions
(134 détections en 5 s) : le parasite vient du câblage de BP5.

Lecture par le Pi (18 déc. 2026, `pinctrl`, relevé toutes les 0,5 s) :
`dtparam=spi=on` commenté dans `config.txt`, aucun `/dev/spidev` ; GPIO9,
10 et 22 à `lo` au repos ; un appui sur BP2 met GPIO9 à 1, BP3 GPIO10, BP4
GPIO22, les deux autres restant à 0 : le niveau du pont (environ 3,4 V,
calcul) est bien lu comme un 1.

Conséquences : SPI0 (GPIO10, 9, 11) est pris par les boutons 4 à 6 (T13 :
passer par SPI1) ; l'encodeur ne reçoit aucun 5 V (P6 satisfait pour J2) ;
le module I2C du LCD, alimenté en 5 V, peut tirer SDA et SCL au-dessus de
3,3 V s'il a ses propres résistances de tirage (à vérifier).

### Mesures

| Date | Mesure | Valeur | Conditions |
|---|---|---|---|
| 17 déc. 2026 | `vcgencmd get_throttled` | `0x0` | depuis le démarrage, surtout au repos |
| 17 déc. 2026 | `vcgencmd measure_volts core` | 1,2563 V | repos |
| 17 déc. 2026 | messages de sous-tension (`dmesg`, `journalctl -k`) | aucun | depuis le démarrage |
| 17 déc. 2026, 20 h 06 | `vcgencmd get_throttled` | `0x50000` (sous-tension et ralentissement survenus, aucun en cours) | 20 min après un démarrage à 19 h 47 |
| 17 déc. 2026 | `journalctl -k` | `Undervoltage detected!` à 19:46:59, `Voltage normalised` à 19:47:11 | pendant le démarrage ; rien ensuite |
| 17 déc. 2026 | `journalctl -k` | `Undervoltage detected!` à 20:15:34, `Voltage normalised` à 20:15:38 | redémarrage suivant (T11) : même pic au démarrage |
| 17 déc. 2026 | tension d'alimentation au multimètre | 5,08 V | propriétaire ; point de mesure (bornes du bloc ou broches du Pi) et charge à préciser |
| 17 déc. 2026 | tension d'alimentation au multimètre, après réglage du potentiomètre du Mean Well | 5,18 V | propriétaire ; au bout du fil qui alimente la carte d'interface, donc avant fusible, transistor et nappe : le Pi reçoit moins (T08) |
| 17 déc. 2026, 20 h 06 | `vcgencmd measure_volts core` | 1,2750 V | — |
| 20 déc. 2026 | `vcgencmd get_throttled` ; `measure_volts core` ; `journalctl -k -b \| grep -i voltage` | `0x0` ; 1,2813 V ; aucun message | 1 min après le redémarrage qui referme la protection (propriétaire) ; point de départ de T08, pas encore E2 (plusieurs jours de lecture) |
| 17 déc. 2026 | mémoire (`free -h`) | 906 Mi au total, 762 Mi disponibles | Raspotify et écran actifs |
| 17 déc. 2026 | écritures sur la carte SD (`audit-ecritures-sd.sh` v1.0, 15 min) | 232 Ko en 44 écritures, environ 925 Ko/h (16 Ko par minute, régulier) ; écrivain vu : `jbd2/mmcblk0p2` (journal ext4) ; fichier modifié : `/var/lib/systemd/timesync/clock` | en lecture, après T11 |
| 17 déc. 2026 | inventaire des écrivains (même outil) | protection lecture seule inactive ; échange `/var/swap` de 512 Mo sur la carte (`dphys-swapfile` actif, 0 utilisé) ; journal `Storage=volatile` (en RAM) ; `rsyslog` inactif ; actifs : `fake-hwclock`, `systemd-timesyncd`, minuteries `logrotate`, `apt-daily`, `apt-daily-upgrade`, `man-db`, `e2scrub_all`, `fstrim` | — |

Un problème d'alimentation a existé par le passé (symptôme non retrouvé). Le
17 décembre, une sous-tension de 12 s a été relevée pendant un démarrage ; le
comportement pendant plusieurs jours de lecture reste à relever (T08). Le
journal système n'est pas persistant : les messages d'un démarrage précédent
sont perdus. Le 19 décembre vers 16:18, le Pi a redémarré sans action du
propriétaire : `get_rsts=1000` (remise sous tension), chien de garde
matériel non armé (`RuntimeWatchdogUSec=0`), mémoire et couche en RAM
quasi vides, aucun redémarrage programmé. Cause à trouver : redémarrage du
Nano (journal des causes en EEPROM à lire, T34), alimentation du Pi (T08)
ou secteur.

## 3. Logiciels

| Élément | Valeur |
|---|---|
| Système | Raspberry Pi OS (Python 3.11, donc base Debian 12 « Bookworm » — à confirmer) |
| Nom d'hôte | `Raspotify` |
| Utilisateur | `cnuma` (pas d'utilisateur `pi`) |
| Récepteur Spotify | paquet `raspotify` 0.48.1, service `raspotify.service`, binaire `/usr/bin/librespot` 0.8.0 |
| Nom Spotify Connect | `SpotiPi - Salon` (`LIBRESPOT_NAME`) |
| Configuration | `/etc/raspotify/conf` (lisible par root seulement) |
| Volume | mixeur logiciel de librespot (`softvol`, valeur par défaut), volume initial 50 ; en usage, volume Spotify haut et niveau réglé à l'ampli (D-22) |
| Format et normalisation | `LIBRESPOT_FORMAT=S32`, normalisation coupée, `LIBRESPOT_DEVICE` vide (D-22, modifié sur le Pi le 18 déc. 2026 ; auparavant S16 par défaut et normalisation dynamique active) |
| Tampon des morceaux | `TMPDIR=/tmp` : librespot télécharge chaque morceau dans `/tmp` ; `/tmp` en RAM (tmpfs de 454 Mo, `tmp.mount`) depuis T11, 17 déc. 2026 ; `raspotify.service` a un `/tmp` privé (`/tmp/systemd-private-…-raspotify.service-…`), dans ce tmpfs ; avant T11, `/tmp` était sur la carte SD |
| Autre librespot | `/usr/local/bin/librespot` 0.7.1, compilé à la main (nov. 2025), **non utilisé** par le service |
| MPRIS / D-Bus | absent des deux librespot : pas de commande locale de la lecture |
| Lecteur des radios (T20, D-20) | `mpg123` 1.31.2 (paquet Debian, candidat relevé le 18 déc. 2026), MP3 seulement, piloté en mode commande (`-R`) par `radio.py` ; à installer protection ouverte. Mesure du 18 déc. 2026 (essai en RAM, `dmix`) : 5,7 % d'un cœur et 6,5 Mo en lecture, librespot 5,7 % en même temps |
| Environnement Python de l'écran | `/opt/lcd-venv` (RPLCD 1.4.0, unidecode) |
| Carte SD en lecture seule (T15, D-09) | `overlayroot` 0.18 (et `cryptsetup`, dépendance) installé le 17 déc. 2026 ; `/` en overlay sur tmpfs et partition de démarrage en lecture seule ; échange supprimé ; minuteries `apt-daily`, `apt-daily-upgrade`, `man-db` désactivées ; 49 paquets du système en attente de mise à jour au 17 déc. 2026 (à faire protection désactivée) ; relevé du 18 déc. 2026 (`findmnt`) : `/` monté par `overlayroot`, couche réelle `/media/root-ro` (`/dev/mmcblk0p2`, ext4, `ro,relatime`), surcouche `/media/root-rw/overlay` en RAM (D-16) |

## 4. Chaîne d'affichage

```text
téléphone ──Spotify Connect──> librespot (raspotify.service)
                                   │ LIBRESPOT_ONEVENT
                                   v
                     /usr/local/bin/spotify-event.sh   (un appel par événement)
                                   │ écrit (RAM)
                                   v
                     /run/librespot/meta.env  (+ lcd_raw.txt, nowplaying.txt)
                                   │ lu toutes les 0,5 s
                                   v
             /usr/local/bin/lcd-watcher.py (lcd-watcher.service) ──I2C──> LCD
```

Affichage du watcher : ligne 1 `Vol:050 ▶ -3:25` (volume, état, temps
restant à droite) ; ligne 2 `Artiste - Titre` qui défile.

Écran de repos (D-08, watcher v1.4) : quand rien ne joue sur le Pi (état
`stopped`, pas encore d'état au démarrage, ou processus librespot disparu),
ligne 1 `SpotiPi - Salon`, ligne 2 vide, rétroéclairage allumé. Le hook v1.5
écrit dans `meta.env` le numéro du processus librespot qui l'appelle
(`LIBRESPOT_PID`) ; le watcher vérifie qu'il existe toujours
(`/proc/<pid>/comm`).

Veille / marche (D-10 à D-12, T16, fusionnée dans `main` en 1.10.0 ;
fichiers installés le 18 déc. 2026 depuis `0f66210`, conformes au dépôt d'après `deploy.ps1 -Verifier`) : `facade.py` (`facade.service`, Python du système, `python3-libgpiod`
1.6.3) lit M/A sur GPIO17, passe en marche quand une lecture démarre, écrit
`ETAT=veille|marche` dans `/run/spotysalon/etat` et envoie l'état au Nano sur
GPIO11 (`nano/README.md`) ; v1.2 (T17, D-18, fusionnée dans `main` en 1.13.0) :
lit aussi BP2 à BP4, un appui réveille le boîtier, met la LED du bouton en
surbrillance et s'inscrit dans `/run/spotysalon/bouton` ; v1.3 (T18, D-19,
fusionnée dans `main` en 1.14.0) : délai de veille lu dans
`/etc/spotysalon/reglages.json`, réglé par la page `http://raspotify.local`
(5 à 120 min ou « jamais ») ; `lcd-watcher` v1.5 éteint l'écran en veille et
affiche le splash au premier réveil ; `lcd-splash` v1.2 ne fait plus que
éteindre l'écran tôt au démarrage. Nano v1.10 (T23, D-13, fusionnée dans
`main` en 1.11.0) : au passage en marche, il allume l'ampli par
infrarouge et le met sur VID3 ; au retour en veille, il l'éteint
(`nano/README.md`).

Démarrage (D-25, T35, fusionnée dans `main` en 1.15.0) : `lcd-splash`
v1.3 affiche `Demarrage` / `Systeme...` ; `facade.py` v1.5 écrit la phase
attendue (`ETAT=attente`, `PHASE=reseau|heure|spotify`) ; `lcd-watcher`
v1.6 l'affiche avec le temps écoulé, puis `Pret, en veille` 2 s avant
l'écran noir.

Radios en direct (T20, D-17, D-20, D-21, D-28, D-29, fusionnée dans `main`
en 1.18.0) : un appui sur BP2 à BP4, inscrit par `facade.py` dans
`/run/spotysalon/bouton`, est lu par `radio.py` (`radio.service`), qui
lance `mpg123` sur le lien de la station (`/etc/spotysalon/reglages.json`)
et écrit `ETAT` (`arret`, `connexion`, `lecture`), la station, le titre
ICY et les messages dans `/run/spotysalon-radio/etat`. La dernière source
demandée l'emporte (D-28) : pendant une lecture Spotify, l'appui rend
Spotify muet (réglage ALSA « Spotify ») et lance la radio ; Spotify mis en
pause puis relancé du téléphone arrête la radio ; un second appui sur la
même station l'arrête et rend Spotify audible ; arrêtée aussi au passage
en veille. Niveau (D-29) : celui de Spotify (`VOLUME` du hook, converti de
la courbe « log » 60 dB de librespot), suivi en direct, plus une
correction en dB de la page (`correction_radio`, 0 par défaut).
`lcd-watcher` v1.8 affiche la station (ligne 1) et le titre ou « En
direct » (ligne 2), même si Spotify joue en silence ; les messages 3 s.
`facade.py` v1.6 compte une radio en cours comme une lecture (veille
automatique) et la surbrillance suit la radio en cours (D-21).
`reglages.py` v1.5 : liens testés automatiquement par le `mpg123` du
boîtier, écoute dans le navigateur (D-21), correction du niveau (D-29).
Pendant l'attente de l'heure (D-24), les boutons sont ignorés : pas de
radio avant la fin du démarrage.

Page d'accueil (T38, D-29, D-30, fusionnée dans `main` en 1.19.0,
déployée le 20 déc. 2026 depuis `57e51e5`) : `reglages.py` v1.6 sert `http://raspotify.local/` : ce qui
joue (Spotify : pochette, titre, artiste, avance, pause ; radio : station,
titre ; sinon en attente), lu toutes les 2 s par `/etat` dans `meta.env`,
`/run/spotysalon-radio/etat` et `/run/spotysalon/etat` ; volume général par
`amixer -c 1 sset 'D10s '` (groupe `audio`) ; boutons BP2 à BP4 et
« Arrêter la radio » déposés dans `/run/reglages-web/appui`, que
`facade.py` v1.7 traite comme un appui réel (« arret » = second appui sur la
station en cours). Volume général de départ (D-30) : −30 dB (97) au
démarrage de la page, sauf lecture déjà lancée. Les réglages passent sur
`/reglages`. Le hook v1.6
ajoute `COVER_URL` (pochette, prise dans `COVERS` de librespot) à
`meta.env`.

Au démarrage (jusqu'à v1.9.0), `lcd-splash.service` affiche 3 s `#cNumaProd` et, ligne 2, la
version et le commit déployé lus dans `/etc/cnuma-release` (par exemple `v1.7.0 63939da` ;
`*` après le commit si des fichiers non commités ont été déployés). Ce fichier
est écrit par `tools/deploy.ps1` (G5) ; `rootfs/etc/cnuma-release` est la
version trouvée sur le Pi (T02), écrite à la main, que le déploiement remplace
sans l'utiliser.

## 5. Fichiers sur le Pi

État après la remise en service (T03), l'écran de repos (T12), les outils de déploiement (T04) et la face avant (T16, déployée le 18 déc. 2026) :

| Fichier | Rôle | État |
|---|---|---|
| `/usr/local/bin/spotify-event.sh` | hook librespot | v1.5 (T12), appelé par `LIBRESPOT_ONEVENT` |
| `/usr/local/bin/lcd-watcher.py` | affichage | v1.5 (T16), écran de repos, extinction en veille, splash au premier réveil ; v1.6 (T35, D-25) : phases du démarrage, installée le 19 déc. 2026 |
| `/usr/local/bin/lcd-splash.py` | écran de démarrage | v1.2 (T16), éteint l'écran tôt au démarrage ; v1.3 (T35, D-25) : `Demarrage` / `Systeme...`, installée le 19 déc. 2026 |
| `/usr/local/bin/facade.py` | face avant : M/A, état veille / marche, liaison vers le Nano | v1.0 (T16), Python du système ; v1.1 (T24) : veille après 15 min sans lecture, déployée le 18 déc. 2026 depuis `feature/veille-auto` (`7d22854`), fusionnée dans `main` en 1.12.0 ; v1.2 (T17) : boutons BP2 à BP4, déployée le 18 déc. 2026 depuis `feature/boutons` (`e25b832`), fusionnée dans `main` en 1.13.0 ; v1.4 et v1.5 (T33, T35, D-24, D-25) : attente de l'heure, phase du démarrage pour l'écran, installées le 19 déc. 2026, fusionnées dans `main` en 1.15.0 |
| `/etc/cnuma-release` | version déployée | écrit par `tools/deploy.ps1` (G5) |
| `/etc/systemd/system/lcd-watcher.service` | service du watcher | actif, `User=cnuma`, Python de `/opt/lcd-venv` |
| `/etc/systemd/system/lcd-splash.service` | service du splash | actif, rattaché à `sysinit.target` (T16) |
| `/etc/systemd/system/facade.service` | service de la face avant | actif (T16) |
| `/usr/local/bin/reglages.py` | page de réglage (`web`, `cnuma`) et copie des réglages sur la carte (`sauver`, root) | v1.0 (T18, D-19), déployée le 18 déc. 2026 (`f129605`), fusionnée dans `main` en 1.14.0 |
| `/etc/systemd/system/reglages-web.service` | page `http://raspotify.local`, port 80 | T18 |
| `/etc/systemd/system/reglages-sauver.path`, `reglages-sauver.service` | copie sur la carte à chaque demande déposée dans `/run/reglages-web/demande.json` | T18 |
| `/etc/systemd/system/raspotify.service.d/attente-heure.conf` | complément de l'unité du paquet : librespot attend l'horloge synchronisée (D-24) | T33, installé le 19 déc. 2026 (`bbe85ad`), fusionné dans `main` en 1.15.0 |
| `/usr/local/bin/raspotify-garde.sh`, `/etc/systemd/system/raspotify-garde.service`, `raspotify-garde.timer` | chien de garde : relance raspotify quand la liaison avec Spotify reste perdue (D-24), ou 60 s après `Spirc shut down unexpectedly` (v1.1, D-26) | T33, idem ; timer activé ; v1.1 (T36) installée le 19 déc. 2026, fusionnée dans `main` en 1.16.0 |
| `/etc/spotysalon/reglages.json` | réglages (délai de veille, stations de BP2 à BP4, volume de la radio), écrits par `reglages-sauver`, lus par `facade.py` v1.3 ; **jamais déployé ni versionné** (valeurs du propriétaire) | T18 |
| `/usr/local/bin/radio.py` | radios en direct : `mpg123` piloté d'après les appuis | v1.0 (T20, D-20), branche `feature/radios`, non déployée |
| `/etc/systemd/system/radio.service` | service des radios, `cnuma`, groupe `audio` | T20, non déployé |
| `/etc/asound.conf` | sortie par défaut | T20 : `dmix`, puis D-28 : réglage « Spotify » (`softvol`) et périphérique « radio » (`rootfs/etc/asound.conf`), installé à la main (`05_BUILD_AND_TEST.md`) ; sur le Pi au 18 déc. 2026 : plug direct vers `hw:1,0` (essai `dmix` en RAM seulement) |
| `/etc/systemd/system/lcd-daemon.service` | ancienne génération | désactivé (D-03), fichier conservé (T09) |
| `/etc/raspotify/conf` | configuration de librespot | `LIBRESPOT_ONEVENT=/usr/local/bin/spotify-event.sh` ajouté en fin de fichier |
| `/etc/systemd/system/tmp.mount` | `/tmp` en RAM (T11), copie de `/usr/share/systemd/tmp.mount` | installé et actif depuis le 17 déc. 2026, procédure T11 de `05_BUILD_AND_TEST.md` (hors `deploy.ps1`) |

Sauvegardes laissées sur le Pi : `spotify-event.sh.v1.3`, `spotify-event.sh.v1.4`,
`lcd-watcher.py.v1.3`, `/etc/raspotify/conf.bak`. Depuis T04, chaque déploiement
sauvegarde les fichiers remplacés dans `/var/backups/spotysalon/<date-heure>/`.

État trouvé avant la remise en service :

| Fichier | Rôle | État au 17 déc. 2026 (avant remise en service) |
|---|---|---|
| `/usr/local/bin/spotify-event.sh` | hook librespot, v1.3 | présent, jamais appelé (pas de `LIBRESPOT_ONEVENT`) |
| `/usr/local/bin/lcd-watcher.py` | affichage, v1.3 | présent |
| `/etc/systemd/system/lcd-watcher.service` | service du watcher | inachevé (un commentaire seul), refusé par systemd |
| `/usr/local/bin/lcd-splash.py`, `lcd-splash.service` | écran de démarrage | fonctionne |
| `/usr/local/bin/lcd_daemon.py`, `lcd-daemon.service` | ancienne génération, lit `/run/nowplaying.json` que plus rien n'écrit | en échec (`User=pi` inexistant) |
| `/usr/local/bin/lcd-marquee.py` | variante plus ancienne du défilement : lit `lcd_cache.txt` / `lcd_raw.txt`, verrou `lcd.lock` partagé avec le hook, s'arrête au changement de morceau | présent, non utilisé |
| `/etc/cnuma-release` | version affichée par le splash | `VERSION=v1.4`, `BUILD_DATE=2025-09-09T22:12:25+02:00` (écrit à la main) |
| `/etc/asound.conf` | sortie par défaut vers le DAC | présent |
| `/etc/raspotify/conf` | configuration de librespot | sans `LIBRESPOT_ONEVENT` |

Ces fichiers, tels que trouvés, sont versionnés sous `rootfs/` (commit « état
trouvé », T02). Le `lcd-watcher.service` d'origine (un commentaire seul) n'a
pas été conservé : il avait déjà été remplacé lors de la remise en service.
