# 03 — Logiciel

Une fiche par composant écrit pour le boîtier, d'après le code de `main`.
Le code fait foi : chaque fiche cite le fichier et sa version d'en-tête.
Vue d'ensemble : `01_ARCHITECTURE.md`.

## Socle

| Élément | Valeur |
|---|---|
| Système | Raspberry Pi OS Lite 64 bits, Debian 12 « Bookworm » (relevé du 20 déc. 2026) ; réinstallation : `05_EXPLOITATION.md` |
| Nom d'hôte, utilisateur | `Raspotify`, `cnuma` |
| Récepteur | paquet `raspotify` 0.48.1, `/usr/bin/librespot` 0.8.0, `raspotify.service` |
| Configuration du récepteur | `/etc/raspotify/conf` (root seulement) : `LIBRESPOT_NAME="SpotiPi - Salon"`, débit 320 kbit/s, format S32, normalisation coupée, sortie par défaut d'ALSA (`LIBRESPOT_DEVICE` vide) (D-22), volume initial 50, `LIBRESPOT_ONEVENT=/usr/local/bin/spotify-event.sh` |
| Python de l'écran | `/opt/lcd-venv` : RPLCD 1.4.0, smbus2 0.5.0, Unidecode 1.4.0 |
| Python de la face avant | Python du système avec `python3-libgpiod` 1.6.3 (API v1) |
| Protection de la carte SD | `overlayroot` : `/` en surcouche sur tmpfs, partition de démarrage en lecture seule (D-09) |

Librespot n'offre aucune commande locale (ni MPRIS ni D-Bus) : le boîtier
peut lire ce qui joue, pas piloter la lecture (pause, morceau suivant).

## Fichiers d'état en RAM

| Fichier | Écrit par | Lu par | Contenu |
|---|---|---|---|
| `/run/librespot/meta.env` | hook | `facade.py`, `lcd-watcher` | `TITLE`, `ARTIST`, `ALBUM`, `DURATION_MS`, `POSITION_MS`, `STATE` (`playing`, `paused`, `stopped`, `unknown`), `UPDATED_TS`, `VOLUME`, `LIBRESPOT_PID` |
| `/run/librespot/lcd_raw.txt` | hook | `lcd-watcher` (détection d'un changement) | titre et artiste bruts, une ligne chacun |
| `/run/librespot/lcd_cache.txt` | hook | personne (ancienne génération) | titre et artiste tronqués à 16 caractères |
| `/run/librespot/nowplaying.txt` | hook | personne (aide au diagnostic) | journal des événements, limité à 600 lignes |
| `/run/spotysalon/etat` | `facade.py` | `lcd-watcher` | `ETAT=veille\|marche` (et `attente` avec `PHASE`, v1.5, D-25), `REVEILS` (nombre de passages en marche), `UPDATED_TS` |
| `/run/spotysalon/bouton` | `facade.py` | personne pour l'instant (futur lecteur de radios, T20) | `BOUTON` (2 à 4, dernier bouton appuyé), `APPUIS` (compteur), `UPDATED_TS` |
| `/run/spotysalon/splash_vu` | `lcd-watcher` | `lcd-watcher` | repère vide : splash déjà montré depuis la mise sous tension |
| `/run/spotysalon/raspotify-garde` | `raspotify-garde.sh` | lui-même | une ligne par relance (secondes depuis le démarrage), pour la limite de 3 par heure |
| `/run/reglages-web/demande.json` | page (`reglages-web`) | `reglages-sauver` | réglages saisis, en attente d'enregistrement |
| `/run/reglages-sauver/resultat` | `reglages-sauver` | page | résultat du dernier enregistrement (`CLE=valeur`) |

Format `CLE=valeur`, une par ligne. Les deux fichiers principaux sont écrits
dans un fichier temporaire puis renommés : un lecteur ne voit jamais un
fichier à moitié écrit. Tout est effacé à chaque démarrage. Seul fichier
d'état gardé sur la carte : `/etc/spotysalon/reglages.json` (page de
réglage, ci-dessous).

---

## Hook librespot — `spotify-event.sh`

| | |
|---|---|
| Fichier | `rootfs/usr/local/bin/spotify-event.sh` → `/usr/local/bin/spotify-event.sh`, v1.5 |
| Lancé par | librespot, à chaque événement (`LIBRESPOT_ONEVENT`), sous l'utilisateur de Raspotify |
| Entrées | variables de librespot : `PLAYER_EVENT`, `NAME`, `ARTISTS`, `ALBUM`, `DURATION_MS`, `POSITION_MS`, `VOLUME`… ; `meta.env` précédent |
| Sorties | fichiers de `/run/librespot/` |

Fonctionnement :

1. `umask 022` : Raspotify impose `077`, l'écran (utilisateur `cnuma`) ne
   pourrait rien lire (P3).
2. Verrou `flock` d'au plus 2 s : librespot peut lancer plusieurs
   événements à la fois ; au-delà, le hook continue sans verrou plutôt
   que de bloquer.
3. État déduit de l'événement : `playing`, `paused`, `stopped` ; un
   `track_changed` garde l'état précédent (un morceau suivant en pause
   reste en pause).
4. Position : celle de l'événement si elle y est ; 0 à un changement de
   morceau ; sinon l'estimation précédente prolongée du temps écoulé, pour
   que le temps restant ne recule pas sur un événement de volume.
5. Champs vides d'un événement partiel : on garde les dernières valeurs
   connues.
6. `LIBRESPOT_PID` : le processus parent s'il s'appelle `librespot`. Si ce
   numéro change, Raspotify a redémarré : l'ancien état est considéré
   comme arrêté (D-08).
7. Écriture de `meta.env` (temporaire puis renommage), puis `exit 0`
   toujours (P2).

Le hook ne fait que des opérations courtes (G1) : il ne lance aucun
processus long et ne touche pas à l'écran.

## Écran — `lcd-watcher.py`

| | |
|---|---|
| Fichier | `rootfs/usr/local/bin/lcd-watcher.py`, v1.6 ; unité `lcd-watcher.service` |
| Lancé par | systemd, `Restart=always` (3 s), utilisateur `cnuma`, groupe `i2c`, Python de `/opt/lcd-venv` |
| Entrées | `meta.env`, `lcd_raw.txt`, `/run/spotysalon/etat`, `/etc/cnuma-release` (splash) |
| Sorties | LCD (I2C `0x27`, bus 1) ; repère `splash_vu` |

Une passe toutes les 0,5 s :

1. **Démarrage** (`ETAT=attente`, D-25) : rétroéclairage allumé, ligne 1
   `Demarrage` et le temps depuis la mise sous tension (`m:ss`), ligne 2
   la phase écrite par `facade.py` : `Attente reseau`, `Attente heure`,
   `Lance Spotify...`. À la fin de l'attente, `Pret, en veille` pendant
   2 s, puis la veille.
2. **Veille** (`ETAT=veille`) : effacement et rétroéclairage éteint, une
   seule fois ; puis rien jusqu'au réveil (D-11).
3. **Réveil** : rétroéclairage rallumé ; au premier réveil depuis la mise
   sous tension (pas de `splash_vu`), splash 3 s : `#cNumaProd`, puis
   version et commit lus dans `/etc/cnuma-release` (`*` si déployé avec des
   fichiers non commités) (D-12).
4. **Repos** (état autre que lecture ou pause, ou librespot disparu) :
   `SpotiPi - Salon` seul (D-08).
5. **Lecture ou pause** : ligne 1 `Vol:050 ▶ -3:25` (volume en %, icône
   lecture ou pause dessinée en caractères personnalisés, temps restant
   calé à droite) ; ligne 2 `Artiste - Titre`, défilement après 0,9 s si
   le texte dépasse 16 caractères.

- Le temps restant est estimé par l'écran entre deux événements
  (`POSITION_MS` + temps écoulé depuis `UPDATED_TS`).
- Le texte passe par `unidecode` : l'écran HD44780 n'a pas d'accents.
- Une ligne n'est réécrite que si elle change (moins de trafic I2C).
- Sans fichier `etat` (`facade.py` arrêté), il se comporte comme la v1.4 :
  écran toujours allumé.
- Toute erreur (écran débranché, I2C) est ignorée et la passe recommence
  0,2 s plus tard.

## Écran noir au démarrage — `lcd-splash.py`

| | |
|---|---|
| Fichier | `rootfs/usr/local/bin/lcd-splash.py`, v1.3 ; unité `lcd-splash.service` |
| Lancé par | systemd, une fois, tôt (`sysinit.target`, sans attendre le réseau), root, avant `facade` et `lcd-watcher` |

Attend `/dev/i2c-1` (15 s au plus), puis affiche `Demarrage` /
`Systeme...`, rétroéclairage allumé (v1.3, D-25) ; `lcd-watcher` prend la
suite avec les phases du démarrage, puis éteint l'écran en veille. Jusqu'à
la v1.2, il éteignait l'écran au plus tôt (D-12). Le nom est historique :
le splash de version est affiché par `lcd-watcher`.

## Face avant — `facade.py`

| | |
|---|---|
| Fichier | `rootfs/usr/local/bin/facade.py`, v1.5 ; unité `facade.service` |
| Lancé par | systemd, `Restart=always` (3 s), utilisateur `cnuma`, groupe `gpio`, Python du système ; `RuntimeDirectory=spotysalon` (crée `/run/spotysalon`, gardé au redémarrage du service) |
| Entrées | GPIO17 (M/A), GPIO9, 10, 22 (BP2 à BP4), `meta.env`, `/etc/spotysalon/reglages.json`, `/run/systemd/timesync/synchronized`, `/proc/net/route` |
| Sorties | `/run/spotysalon/etat` et `bouton` ; trames vers le Nano sur GPIO11 ; journal (`journalctl -u facade`) |

Boucle toutes les 20 ms :

1. **M/A** : un appui validé par 3 passes stables (environ 60 ms
   d'antirebond) bascule veille ↔ marche ; il faut relâcher avant l'appui
   suivant.
2. **Lecture** : toutes les 0,5 s, lit `meta.env` ; le passage à « en
   lecture » (`STATE=playing` et librespot vivant) fait passer en marche
   (D-10).
3. **Veille automatique** : en marche, sans lecture depuis le délai
   réglé, retour en veille (D-14). Délai lu dans
   `/etc/spotysalon/reglages.json` (5 à 120 min, ou « jamais »), revu
   toutes les 5 s et relu s'il a changé ; 15 min s'il manque ou est
   invalide (v1.3, D-19). Le délai repart à chaque passage en marche et tant
   qu'une lecture est en cours ; « sans lecture » : pause, arrêt ou
   librespot absent.
4. **Boutons BP2 à BP4** (D-18) : chacun son antirebond (3 passes) ; un
   appui maintenu compte une fois. Un appui validé : écrit `bouton`, met la
   LED du bouton en surbrillance, relance le délai de veille, et fait
   passer en marche si besoin.
5. **Nano** : l'état (`ETAT`) est envoyé à chaque changement et au moins
   toutes les 2 s (« Pi vivant ») ; le niveau des LED en marche (`NIVEAU`,
   50) et la surbrillance (`SURBRILLANCE`) toutes les 30 s, et la
   surbrillance aussi à chaque appui. Au retour en veille, la surbrillance
   est effacée (255).

- v1.4 (D-24) : au démarrage, tant que l'horloge
  n'est pas synchronisée (`/run/systemd/timesync/synchronized`) et que
  librespot ne tourne pas, aucune trame `ETAT` (le Nano garde son
  animation d'attente) mais `ATTENTE 1` toutes les 2 s ; boutons et
  lecture ignorés. Ensuite, fonctionnement ci-dessus, sans retour en
  attente.
- v1.5 (D-25) : pendant l'attente, `etat` contient
  `ETAT=attente` et `PHASE=reseau|heure|spotify` (route par défaut,
  heure synchronisée, librespot lancé), affichés par `lcd-watcher` v1.6.
- Démarre toujours en veille (D-12) : un redémarrage du service en marche
  ramène en veille, et le Nano éteint l'ampli (D-13).
- Chaque changement est écrit dans le journal : `attente : heure`,
  `heure synchronisée et librespot lancé : fin de l'attente`,
  `marche (bouton M/A)`, `marche (lecture)`, `bouton BP2` puis
  `marche (bouton BP2)`, `veille (bouton M/A)`,
  `veille (15 min sans lecture)`, `délai de veille : 30 min`.
- Une trame est émise par attente active (`time.sleep` n'est pas assez
  précis) : 60 à 200 ms toutes les 2 s, d'où environ 7,9 % d'un cœur et
  8,5 Mo (relevé G6 de la v1.2, 18 déc. 2026, test B9). Pendant l'envoi
  d'une trame, les boutons ne sont pas lus : un appui très bref peut être
  manqué (D-18).
- Erreur GPIO ou `/run` : écrite dans le journal, nouvel essai 1 s plus
  tard ; une panne du service ne touche pas à la musique (P2).
- Variables d'environnement : `FACADE_INACTIVITE_S` (délai de la veille
  automatique en secondes, prime sur le fichier de réglages ; réduit pour
  un test sans modifier le fichier installé, `05_BUILD_AND_TEST.md`) ;
  `FACADE_RUN_DIR`, `FACADE_META` et `FACADE_REGLAGES` (chemins, pour la
  simulation sur le PC, `tools/test_facade.py`).

## Page de réglage — `reglages.py`

| | |
|---|---|
| Fichier | `rootfs/usr/local/bin/reglages.py`, v1.0 ; unités `reglages-web.service`, `reglages-sauver.path`, `reglages-sauver.service` |
| Rôle `web` | `reglages-web.service`, `Restart=always` (3 s), utilisateur `cnuma`, seul droit ajouté `CAP_NET_BIND_SERVICE` (port 80), système en lecture seule pour lui (`ProtectSystem=strict`) |
| Rôle `sauver` | `reglages-sauver.service`, root, une fois par demande, lancé par `reglages-sauver.path` quand `/run/reglages-web/demande.json` change |
| Entrées | formulaire de la page ; `/etc/spotysalon/reglages.json` |
| Sorties | `demande.json` (page) ; `reglages.json` et `resultat` (copie root) ; journaux `journalctl -u reglages-web`, `-u reglages-sauver` |

Fonctionnement (D-15, D-16, D-19) :

1. La page affiche les réglages courants : délai de veille (5 à 120 min,
   ou « jamais »), pour BP2 à BP4 le nom de la station (32 caractères au
   plus) et le lien du flux, volume de la radio (0 à 100), et le résultat
   du dernier enregistrement.
2. « Enregistrer » : les valeurs sont contrôlées ; un envoi venu d'une
   autre page web est refusé (en-tête `Origin`). La page écrit seulement
   `demande.json`, en RAM.
3. `reglages-sauver` revérifie la demande avec les mêmes règles, remonte
   la couche réelle de la carte (`/media/root-ro`) en écriture, y écrit
   le fichier (temporaire, `fsync`, renommage), vide le cache, la remet
   en lecture seule (5 essais, vérifié), puis écrit la même copie dans
   `/etc` pour le système en marche.
4. En cas d'échec, rien n'est perdu en silence : le message va dans
   `resultat` (affiché par la page) et dans le journal ; une couche
   restée ouverte demande un redémarrage du Pi (R11).

- Format de `reglages.json` : `version` (1), `veille` (minutes ou
  `"jamais"`), `volume_radio`, `boutons` (`"2"` à `"4"`, chacun `nom` et
  `url`).
- Bibliothèque standard de Python seulement ; ne touche jamais à
  `raspotify.service` (P2).
- Simulation sur le PC : `tools/test_reglages.py` (variables
  `REGLAGES_*`).

## Chien de garde — `raspotify-garde.sh`

| | |
|---|---|
| Fichier | `rootfs/usr/local/bin/raspotify-garde.sh`, v1.1 ; unités `raspotify-garde.timer`, `raspotify-garde.service` |
| Lancé par | le timer, 5 min après le démarrage puis chaque minute ; root (lecture du journal de raspotify et relance) |
| Entrées | `systemctl` (état, `MainPID`, heure de démarrage de raspotify) ; `journalctl` (messages de librespot) |
| Sorties | relance de `raspotify.service` ; `/run/spotysalon/raspotify-garde` ; journal `journalctl -u raspotify-garde` |

Une passe (D-24, D-26) :

1. Rien si raspotify n'est pas `active` (arrêté ou en attente de l'heure :
   le paquet a déjà `Restart=always`).
2. Signe B : dernier `Spirc shut down unexpectedly` écrit par le processus
   librespot en cours (filtre `_PID` : une panne d'avant une relance ne
   compte plus), il y a 60 s ou plus.
3. Sinon, signe A, seulement si raspotify tourne depuis 5 min : au moins
   20 `Websocket connection failed` en 3 min, dont 5 dans la dernière
   minute (librespot réessaie toutes les 6 s).
4. Panne vue : si moins de 3 relances dans l'heure (âges comptés sur
   l'horloge monotone, insensible aux sauts d'heure), écrit
   `liaison Spotify perdue (…) : relance de raspotify` et relance ; sinon
   écrit `… pas de relance`.

- Délai de retour de la musique : 1 à 2 min environ après la chute de
  Spirc (60 s de grâce, puis la passe suivante) ; la lecture est à
  relancer depuis le téléphone (D-26).
- Simulation sur le PC : `tools/test_raspotify_garde.sh` (21 cas ;
  `SYSTEMCTL`, `JOURNALCTL`, `DATE`, `ETAT_DIR`, `UPTIME_FILE`
  remplaçables).

## Attente de l'heure — `attente-heure.conf`

| | |
|---|---|
| Fichier | `rootfs/etc/systemd/system/raspotify.service.d/attente-heure.conf` (complément de l'unité du paquet, qui n'est pas modifiée) |
| Effet | `ExecStartPre` attend `/run/systemd/timesync/synchronized` (écrit par `systemd-timesyncd` à la première synchronisation), toutes les 2 s, sans limite (`TimeoutStartSec=infinity`) |

Sans horloge sauvegardée (pas de RTC, carte en lecture seule, D-09), le Pi
démarre avec l'heure de la dernière image ; une session Spotify ouverte
avant le saut d'horloge peut se bloquer (D-24). Pendant l'attente,
raspotify est `activating` et l'appareil n'apparaît pas dans Spotify. Pris
en compte au démarrage suivant du Pi après un déploiement.

## Programme du Nano — `spotysalon-nano.ino`

| | |
|---|---|
| Fichier | `nano/spotysalon-nano/spotysalon-nano.ino`, v1.10 (7 694 octets sur 14 336, 344 octets de RAM sur 1 024) |
| Installé par | téléversement depuis le PC (`docs/codex/05_BUILD_AND_TEST.md`) ; image d'origine dans `nano/origine/` |
| Entrées | A7 (trames du Pi) ; port série (commandes de test) |
| Sorties | D2 (alimentation du Pi), LED des boutons, D4 (infrarouge), port série (journal) |

États :

```mermaid
stateDiagram-v2
    [*] --> CHENILLARD : mise sous tension
    CHENILLARD --> ATTENTE_PI : fin du chenillard, Pi alimenté
    ATTENTE_PI --> FIN_ATTENTE : première trame ETAT
    ATTENTE_PI --> ATTENTE_HEURE : trame ATTENTE 1 (v1.12)
    ATTENTE_HEURE --> FIN_ATTENTE : première trame ETAT
    ATTENTE_HEURE --> ATTENTE_PI : 7 s sans trame
    FIN_ATTENTE --> VEILLE : ETAT 0
    FIN_ATTENTE --> MARCHE : ETAT 1
    VEILLE --> MARCHE : ETAT 1 (ampli allumé)
    MARCHE --> VEILLE : ETAT 0 (ampli éteint)
    VEILLE --> ATTENTE_PI : 7 s sans trame
    MARCHE --> ATTENTE_PI : 7 s sans trame
```

- La boucle ne bloque jamais longtemps : réception, commandes de test, LED
  et séquence infrarouge sont servies à chaque tour. Seule l'émission d'un
  code infrarouge occupe le Nano environ 170 ms ; une trame du Pi reçue à
  ce moment est perdue, puis répétée par le Pi.
- **Réception** : la ligne A7 est échantillonnée en continu ; les
  impulsions sont classées par durée (début, bit 0, bit 1) ; 24 bits
  reçus et CRC-8 juste : l'ordre est appliqué. Un niveau d'appui (900 et
  plus) abandonne la trame en cours. La trame `ATTENTE` (`0x04`, D-24),
  reçue pendant la vague, fait passer en « attente de l'heure » : les six
  LED respirent ensemble jusqu'à la première trame `ETAT` (v1.12, T34 ;
  ignorée jusqu'à v1.11).
- **LED** : niveaux perçus corrigés pour l'œil (rapport cyclique = niveau²
  / 255) ; chenillard, vague, respiration commune, respiration et fin d'attente :
  `nano/README.md`.
- **Ampli** : le Nano retient le dernier ordre envoyé (éteint après une
  mise sous tension) et n'envoie une séquence que s'il change (D-13).
  Allumage : `C03F`, puis `CE31` à 3 s et 6 s ; extinction : `C03F`, puis
  `9F60` à 1 s. NEC, constructeur `80 70`, chaque code émis deux fois.
- **Porteuse 38 kHz** : produite par une boucle de durée fixe (la
  bibliothèque IRremote émet sur D3, prise par une LED) ; sa fréquence
  dépend du code produit par le compilateur, à recompter après un
  changement d'avr-gcc (`09_PIEGES.md`, `05_BUILD_AND_TEST.md`).
- **Redémarrages** : la cause des 16 derniers est gardée en EEPROM.

Commandes du port série (115200 bauds, terminées par Entrée) :

| Commande | Effet |
|---|---|
| `e0`, `e1` | comme une trame `ETAT` veille, marche |
| `n<niveau>` | niveau des LED en marche (0 à 255) |
| `s<index>` | bouton en surbrillance (0 à 5 ; 255 aucun) |
| `h` | état courant, ampli compris |
| `a1`, `a0` | séquence d'allumage, d'extinction de l'ampli |
| `i<code>` | un code NEC en hexadécimal (`ic03f`) |
| `d` | état interne et niveaux des LED |
| `r`, `z` | relire, effacer le journal des redémarrages (EEPROM) |

Ouvrir le port série avec DTR (moniteur de l'IDE) redémarre le Nano, donc
coupe le Pi (R9).

## Outils du PC

| Outil | Rôle | Documentation |
|---|---|---|
| `tools/check.ps1` | contrôles avant livraison : `git diff --check`, absence de CR, `bash -n`, compilation Python, analyse PowerShell | `05_BUILD_AND_TEST.md` |
| `tools/deploy.ps1` + `tools/deploy-install.sh` | déploiement sur le Pi : paquet, manifeste sha256, installation des seuls fichiers changés, sauvegarde, `/etc/cnuma-release` ; `-Verifier` compare le Pi au dépôt | `05_BUILD_AND_TEST.md` ; `05_EXPLOITATION.md` |
| `tools/test_facade.py` | simulation de `facade.py` sur le PC (GPIO simulées) | cahier de tests, F1 |
| `tools/test_lcd_demarrage.py` | simulation des écrans de démarrage de `lcd-watcher` | cahier de tests, H10 |
| `tools/test_reglages.py` | simulation de la page de réglage et de la copie sur la carte | cahier de tests, W1 |
| `tools/test_raspotify_garde.sh` | simulation du chien de garde (21 cas) | cahier de tests, H13 |
| `tools/pi/` | diagnostics lancés à la main sur le Pi (audit des écritures sur la carte SD…) | `05_BUILD_AND_TEST.md` |
| `tools/nano/` | croquis de diagnostic du Nano (`diag-boutons`) | `05_BUILD_AND_TEST.md` |

## Fichiers présents sur le Pi mais inutilisés

`lcd_daemon.py`, `lcd-daemon.service` (désactivé, D-03), `lcd-marquee.py`,
`/usr/local/bin/librespot` 0.7.1 (compilé à la main, non utilisé par le
service) : ménage prévu (T09, DT1). Versionnés sous `rootfs/` tels que
trouvés.
