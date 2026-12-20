# 03 — Logiciel

Une fiche par composant écrit pour le boîtier, d'après le code de `main`.
Le code fait foi : chaque fiche cite le fichier et sa version d'en-tête.
Vue d'ensemble : `01_ARCHITECTURE.md`.

## Socle

| Élément | Valeur |
|---|---|
| Système | Raspberry Pi OS (Python 3.11, base Debian 12 « Bookworm » à confirmer) |
| Nom d'hôte, utilisateur | `Raspotify`, `cnuma` |
| Récepteur | paquet `raspotify` 0.48.1, `/usr/bin/librespot` 0.8.0, `raspotify.service` |
| Configuration du récepteur | `/etc/raspotify/conf` (root seulement) : `LIBRESPOT_NAME="SpotiPi - Salon"`, débit 320 kbit/s, format S32, normalisation coupée, sortie par défaut d'ALSA (`LIBRESPOT_DEVICE` vide) (D-22), volume initial 50, `LIBRESPOT_ONEVENT=/usr/local/bin/spotify-event.sh` |
| Python de l'écran | `/opt/lcd-venv` : RPLCD 1.4.0, unidecode |
| Python de la face avant | Python du système avec `python3-libgpiod` 1.6.3 (API v1) |
| Lecteur de radios | `mpg123` 1.31.2 (paquet Debian, MP3 seulement, D-20) |
| Sortie audio | `/etc/asound.conf` (installé à la main, hors déploiement) : `pcm.!default` = réglage `softvol` « Spotify » (carte 1) → `dmix` `dacpartage` (`hw:1,0`, S32_LE, 44 100 Hz, période 1024, tampon 8192, `ipc_key 5571`, droits `0666`) ; `pcm.radio` → même `dmix` (D-20, D-28) |
| Protection de la carte SD | `overlayroot` : `/` en surcouche sur tmpfs, partition de démarrage en lecture seule (D-09) |

Librespot n'offre aucune commande locale (ni MPRIS ni D-Bus) : le boîtier
peut lire ce qui joue, pas piloter la lecture (pause, morceau suivant).

## Fichiers d'état en RAM

| Fichier | Écrit par | Lu par | Contenu |
|---|---|---|---|
| `/run/librespot/meta.env` | hook | `facade.py`, `lcd-watcher`, `radio.py`, page d'accueil | `TITLE`, `ARTIST`, `ALBUM`, `DURATION_MS`, `POSITION_MS`, `STATE` (`playing`, `paused`, `stopped`, `unknown`), `UPDATED_TS`, `VOLUME`, `LIBRESPOT_PID`, `COVER_URL` (pochette, hook v1.6, T38) |
| `/run/reglages-web/appui` | page d'accueil (`reglages.py` v1.6) | `facade.py` v1.7 | `APPUI` (`2` à `4` ou `arret`), `ID` (unique), `UPDATED_TS` ; T38 |
| `/run/librespot/lcd_raw.txt` | hook | `lcd-watcher` (détection d'un changement) | titre et artiste bruts, une ligne chacun |
| `/run/librespot/lcd_cache.txt` | hook | personne (ancienne génération) | titre et artiste tronqués à 16 caractères |
| `/run/librespot/nowplaying.txt` | hook | personne (aide au diagnostic) | journal des événements, limité à 600 lignes |
| `/run/spotysalon/etat` | `facade.py` | `lcd-watcher` | `ETAT=veille\|marche` (et `attente` avec `PHASE`, v1.5, D-25), `REVEILS` (nombre de passages en marche), `UPDATED_TS` |
| `/run/spotysalon/bouton` | `facade.py` | `radio.py` | `BOUTON` (2 à 4, dernier bouton appuyé), `APPUIS` (compteur), `UPDATED_TS` |
| `/run/spotysalon-radio/etat` | `radio.py` | `facade.py`, `lcd-watcher` | `ETAT` (`arret`, `connexion`, `lecture`), `BOUTON`, `STATION`, `TITRE` (ICY), `MESSAGE1`, `MESSAGE2`, `MESSAGE_TS`, `UPDATED_TS` ; réécrit au moins toutes les 5 s, considéré périmé (service arrêté) après 15 s |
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
| Fichier | `rootfs/usr/local/bin/spotify-event.sh` → `/usr/local/bin/spotify-event.sh`, v1.6 (`COVER_URL`, T38) |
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
| Fichier | `rootfs/usr/local/bin/lcd-watcher.py`, v1.8 ; unité `lcd-watcher.service` |
| Lancé par | systemd, `Restart=always` (3 s), utilisateur `cnuma`, groupe `i2c`, Python de `/opt/lcd-venv` |
| Entrées | `meta.env`, `lcd_raw.txt`, `/run/spotysalon/etat`, `/run/spotysalon-radio/etat`, `/etc/cnuma-release` (splash) |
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
4. **Message de la radio** (v1.8) : 3 s, par-dessus tout sauf la veille
   (`BP4 : aucune` / `station reglee`, `BP2 : flux` / `indisponible`,
   `Radio impossible` / `melangeur absent`).
5. **Radio en cours** (v1.8, D-28) : ligne 1 le nom de la station, ligne 2
   `Connexion...`, puis le titre ICY qui défile, ou `En direct` ; même si
   Spotify joue en silence.
6. **Repos** (état autre que lecture ou pause, ou librespot disparu) :
   `SpotiPi - Salon` seul (D-08).
7. **Lecture ou pause** : ligne 1 `Vol:050 ▶ -3:25` (volume en %, icône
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
| Fichier | `rootfs/usr/local/bin/facade.py`, v1.7 (appuis de la page d'accueil, T38) ; unité `facade.service` |
| Lancé par | systemd, `Restart=always` (3 s), utilisateur `cnuma`, groupe `gpio`, Python du système ; `RuntimeDirectory=spotysalon` (crée `/run/spotysalon`, gardé au redémarrage du service) |
| Entrées | GPIO17 (M/A), GPIO9, 10, 22 (BP2 à BP4), `meta.env`, `/run/spotysalon-radio/etat`, `/etc/spotysalon/reglages.json`, `/run/systemd/timesync/synchronized`, `/proc/net/route` |
| Sorties | `/run/spotysalon/etat` et `bouton` ; trames vers le Nano sur GPIO11 ; journal (`journalctl -u facade`) |

Boucle toutes les 20 ms :

1. **M/A** : un appui validé par 3 passes stables (environ 60 ms
   d'antirebond) bascule veille ↔ marche ; il faut relâcher avant l'appui
   suivant.
2. **Lecture** : toutes les 0,5 s, lit `meta.env` et l'état de la radio ;
   le passage à « en lecture » (`STATE=playing` et librespot vivant, ou
   radio en connexion ou en lecture, v1.6) fait passer en marche (D-10).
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
   est effacée (255). Hors des 3 s qui suivent un appui (temps laissé à
   `radio.py`), la surbrillance est le bouton de la radio en cours, ou
   aucune (v1.6, D-21) : elle s'efface quand la radio s'arrête.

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

## Page d'accueil et page de réglage — `reglages.py`

| | |
|---|---|
| Fichier | `rootfs/usr/local/bin/reglages.py`, v1.6 ; unités `reglages-web.service` (groupe `audio` depuis T38), `reglages-sauver.path`, `reglages-sauver.service` |
| Rôle `web` | `reglages-web.service`, `Restart=always` (3 s), utilisateur `cnuma`, seul droit ajouté `CAP_NET_BIND_SERVICE` (port 80), système en lecture seule pour lui (`ProtectSystem=strict`) |
| Rôle `sauver` | `reglages-sauver.service`, root, une fois par demande, lancé par `reglages-sauver.path` quand `/run/reglages-web/demande.json` change |
| Entrées | formulaire de la page ; `/etc/spotysalon/reglages.json` |
| Sorties | `demande.json` (page) ; `reglages.json` et `resultat` (copie root) ; journaux `journalctl -u reglages-web`, `-u reglages-sauver` |

Page d'accueil `/` (v1.6, T38, D-29) : page fixe, remplie toutes les 2 s
par `GET /etat` (JSON) : source (`radio` si `radio.py` joue ou se
connecte, sinon `spotify` en lecture ou en pause, sinon `rien`), titre,
artiste, album, pochette (`COVER_URL`, `https://` seulement), avance
estimée ; station et titre de la radio ; état de la façade ; volume du DAC
(`amixer -c 1 sget 'D10s '`, gardé 1,5 s) ; noms des stations. Le curseur
envoie `POST /volume` (0 à 127, toutes les 250 ms au plus pendant le
glissement) ; les boutons envoient `POST /bouton` (`n=2` à `4` ou
`arret`), qui écrit `/run/reglages-web/appui`, traité par `facade.py`
comme un appui réel. `/etat`, `/volume` et `/bouton` exigent l'en-tête
`X-SpotySalon: 1` (R10) ; le texte n'est jamais inséré en HTML (JS,
`textContent`). Au démarrage du service (D-30), le volume du DAC est mis
à −30 dB (97), sauf si Spotify est lancé (lecture ou pause) ou une radio
en cours ; 30 essais toutes les 2 s si le DAC USB n'est pas prêt ; l'unité
démarre après `alsa-restore.service`.

Page de réglage `/reglages` (D-15, D-16, D-19) ; un envoi sur `/` est
encore accepté :

1. La page affiche les réglages courants : délai de veille (5 à 120 min,
   ou « jamais »), pour BP2 à BP4 le nom de la station (32 caractères au
   plus) et le lien du flux, la correction du niveau de la radio (−20 à
   +20 dB, 0 par défaut, D-29), et le résultat du dernier enregistrement.
   Liens : `http` ou `https`, MP3 seulement (`.aac`, `.m3u8`, `.pls`…
   refusés, D-20) ; un bouton « Écouter ici » joue le flux dans le
   navigateur (D-21).
   Test automatique (v1.4, D-21) : au chargement et 0,8 s après chaque
   frappe, la page demande `GET /tester?url=…` (en-tête `X-SpotySalon: 1`
   exigé), qui fait décoder le lien par `mpg123 -v -t -n 40` (sans son,
   12 s au plus, 3 tests à la fois, résultat gardé 60 s) ; ✓ ou ✗ sous le
   lien. Serveur multitâche : la page reste servie pendant un test.
2. « Enregistrer » : les valeurs sont contrôlées, chaque lien est retesté
   (lien illisible refusé) ; un envoi venu d'une autre page web est refusé
   (en-tête `Origin`). La page écrit seulement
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
  `"jamais"`), `correction_radio` (dB), `boutons` (`"2"` à `"4"`, chacun
  `nom` et `url`). Un ancien `volume_radio` est ignoré.
- Bibliothèque standard de Python seulement ; ne touche jamais à
  `raspotify.service` (P2).
- Simulation sur le PC : `tools/test_reglages.py` (variables
  `REGLAGES_*`, faux `mpg123` par `REGLAGES_MPG123`).

## Radios en direct — `radio.py`

| | |
|---|---|
| Fichier | `rootfs/usr/local/bin/radio.py`, v1.2 ; unité `radio.service` |
| Lancé par | systemd, `Restart=always` (3 s), utilisateur `cnuma`, groupe `audio`, Python du système ; `NoNewPrivileges`, `ProtectSystem=strict`, `ProtectHome`, `PrivateTmp` ; `RuntimeDirectory=spotysalon-radio` |
| Entrées | `/run/spotysalon/bouton` et `etat` (`facade.py`), `meta.env` (`STATE`, `VOLUME`), `/etc/spotysalon/reglages.json`, `/etc/asound.conf` (présence du mélangeur) |
| Sorties | `mpg123` (mode commande `-R`, sortie `-o alsa -a radio`, 44 100 Hz) ; réglage ALSA « Spotify » (`amixer -c 1`) ; `/run/spotysalon-radio/etat` ; journal (`journalctl -u radio`) |

Boucle toutes les 0,2 s (D-17, D-20, D-21, D-28, D-29) :

1. **Appui** : un nouvel appui (`APPUIS`, `UPDATED_TS`) sur le bouton de la
   station en cours l'arrête ; sur un autre bouton, lance sa station. Sans
   station réglée, ou sans `type dmix` ni `pcm.radio` dans
   `/etc/asound.conf`, message 3 s et rien ne joue. Un appui antérieur au
   démarrage du service n'est pas rejoué.
2. **Lecture** : `mpg123` reçoit `SILENCE`, `VOLUME`, puis `LOAD <lien>` ;
   `ETAT=connexion` jusqu'au premier son, puis `lecture` ; le titre vient
   des lignes `ICY-META: StreamTitle=…`. Pas de son en 15 s, flux coupé
   ou erreur : nouvel essai 5 s plus tard, abandon après 3 échecs de suite
   (`BPn : flux` / `indisponible`) ; 30 s de lecture remettent le compte à
   zéro.
3. **Spotify** : au lancement d'une radio, réglage « Spotify » à 0 %
   (`Spotify muet`) ; à l'arrêt, 100 % (`Spotify audible`). Une lecture
   Spotify qui démarre (passage de pause ou d'arrêt à `playing`) arrête la
   radio ; un changement de morceau ne compte pas. Sans radio, le réglage
   est remis à 100 % toutes les 10 s et au démarrage du service (si le
   service tombe pendant une radio, Spotify ne reste pas muet).
4. **Niveau** (D-29) : volume de Spotify (`VOLUME` sur 65 535) converti de
   la courbe « log » 60 dB de librespot en gain linéaire pour `mpg123`
   (`VOLUME` en %), relatif au volume initial 50 %, plus la correction
   de la page, plafonné à 100 % ; suivi en direct.
5. **Veille** : au passage en veille (changement d'état de `facade.py`),
   la radio s'arrête.

- Réglages relus toutes les 2 s s'ils ont changé.
- Charge (essai du 18 déc. 2026) : `mpg123` environ 6 % d'un cœur, 6,5 Mo.
- La plage de 60 dB et le volume initial de 50 % sont repris de
  `/etc/raspotify/conf` : à revoir si ces réglages changent.
- Variables d'environnement pour la simulation sur le PC
  (`tools/test_radio.py`) : `RADIO_RUN_DIR`, `RADIO_BOUTON`,
  `RADIO_FACADE`, `RADIO_META`, `RADIO_REGLAGES`, `RADIO_ASOUND`,
  `RADIO_MPG123`, `RADIO_AMIXER`.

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
| `tools/test_reglages.py` | simulation de la page d'accueil, de la page de réglage et de la copie sur la carte | cahier de tests, W1, R3, U1 |
| `tools/test_radio.py` | simulation de `radio.py` (faux `mpg123`, faux `amixer`) | cahier de tests, R1 |
| `tools/test_watcher.py` | simulation de l'écran radio de `lcd-watcher` | cahier de tests, R2 |
| `tools/test_raspotify_garde.sh` | simulation du chien de garde (21 cas) | cahier de tests, H13 |
| `tools/pi/` | diagnostics lancés à la main sur le Pi (audit des écritures sur la carte SD, essai du mélangeur `essai-dmix.sh`…) | `05_BUILD_AND_TEST.md` |
| `tools/nano/` | croquis de diagnostic du Nano (`diag-boutons`) | `05_BUILD_AND_TEST.md` |

## Fichiers présents sur le Pi mais inutilisés

`lcd_daemon.py`, `lcd-daemon.service` (désactivé, D-03), `lcd-marquee.py`,
`/usr/local/bin/librespot` 0.7.1 (compilé à la main, non utilisé par le
service) : ménage prévu (T09, DT1). Versionnés sous `rootfs/` tels que
trouvés.
