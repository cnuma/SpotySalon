# 01 — Architecture

Le boîtier rend Spotify Connect à un ampli hi-fi sans réseau. Il réunit un
Raspberry Pi 3B (lecture, écran, logique veille / marche), un Arduino Nano
(alimentation du Pi, LED de la face avant, télécommande infrarouge de
l'ampli) et un DAC USB. Détail du matériel : `02_MATERIEL.md` et
`docs/codex/00_CONTEXT.md` § 2.

## Vue d'ensemble

```mermaid
flowchart LR
    tel[Téléphone<br/>app Spotify] -- Spotify Connect --> lib
    subgraph Pi[Raspberry Pi 3B]
        lib[librespot<br/>raspotify.service]
        hook[spotify-event.sh]
        run1[("/run/librespot<br/>meta.env")]
        fac[facade.py<br/>facade.service]
        run2[("/run/spotysalon<br/>etat")]
        lcdw[lcd-watcher.py<br/>lcd-watcher.service]
        lib -- événement --> hook --> run1
        run1 --> fac --> run2
        run1 --> lcdw
        run2 --> lcdw
        web[reglages.py<br/>reglages-web.service] -- demande en RAM --> sauv[reglages-sauver<br/>root]
        sauv --> regl[("/etc/spotysalon<br/>reglages.json")]
        regl -- délai de veille --> fac
        garde[raspotify-garde<br/>chaque minute] -. relance si liaison perdue .-> lib
    end
    nav[Navigateur<br/>réseau de la maison] -- "http://raspotify.local" --> web
    lib -- USB, ALSA hw:1,0 --> dac[DAC USB<br/>Topping D10s] --> ampli[Ampli<br/>Harman Kardon, VID3]
    lcdw -- I2C 0x27 --> lcd[LCD 16×2]
    ma[Bouton M/A] -- GPIO17 --> fac
    bp[Boutons BP2 à BP4] -- GPIO9, 10, 22 --> fac
    fac -- trames, GPIO11 → A7 --> nano[Arduino Nano]
    nano -- D3, D5, D6, D9, D10, D11 --> led[LED des 6 boutons]
    nano -- D4, infrarouge NEC --> ampli
    nano -- D2 → IRF4905 --> alim[Alimentation du Pi]
```

Quatre chaînes se partagent le boîtier ; seule la première est
indispensable, et aucune des autres ne doit la gêner (P2).

### 1. Audio

Téléphone → serveurs Spotify → `librespot` (paquet Raspotify,
`raspotify.service`) → ALSA, sortie par défaut `hw:1,0`
(`/etc/asound.conf`) → DAC USB → ampli, entrée VID3.

- Le téléphone ne fait que piloter : le Pi télécharge lui-même le flux.
- Le volume est celui du mixeur logiciel de librespot, réglé au téléphone ;
  le volume du DAC n'est pas touché.
- Nom vu par le téléphone : `SpotiPi - Salon` (`LIBRESPOT_NAME`), stable
  (G10).
- Deux exceptions décidées à la règle « ne pas toucher à
  `raspotify.service` » (D-24, D-26) : le complément
  `raspotify.service.d/attente-heure.conf` retarde son démarrage jusqu'à
  ce que l'horloge soit synchronisée, sans limite de durée ; le chien de
  garde `raspotify-garde` le relance quand la liaison avec Spotify est
  perdue (§ 5). Rien d'autre ne le redémarre ni ne le reconfigure ; sa
  configuration (`/etc/raspotify/conf`) est hors du déploiement
  automatique.

### 2. Affichage

`librespot` appelle `spotify-event.sh` à chaque événement de lecture
(`LIBRESPOT_ONEVENT`). Le hook écrit l'état courant en RAM dans
`/run/librespot/meta.env` (titre, artiste, volume, position, état, numéro
du processus librespot) et rend la main aussitôt (G1, P2). `lcd-watcher`
relit ce fichier toutes les 0,5 s et n'écrit sur l'écran que ce qui change.

| Situation | Écran |
|---|---|
| mise sous tension, jusqu'à la fin du démarrage | `Demarrage` et le temps écoulé, puis la phase attendue : `Attente reseau`, `Attente heure`, `Lance Spotify...` ; enfin `Pret, en veille` pendant 2 s (D-25) |
| veille | noir, rétroéclairage éteint (D-11) |
| marche, rien ne joue (arrêt, pas encore d'état, librespot disparu) | `SpotiPi - Salon` seul (D-08) |
| marche, lecture ou pause | ligne 1 : volume, état, temps restant ; ligne 2 : `Artiste - Titre` qui défile |
| premier réveil après une mise sous tension | splash 3 s : `#cNumaProd`, version et commit déployés (D-12) |

### 3. Face avant : veille / marche

Le Pi tient seul l'état veille / marche (D-10, G2) : `facade.py` lit le
bouton M/A (GPIO17), les boutons BP2 à BP4 (GPIO9, 10, 22) et `meta.env`,
puis :

- passe en marche quand une lecture démarre ou sur un appui en veille ;
  repasse en veille sur un appui en marche ;
- sur un appui sur BP2, BP3 ou BP4 : passe en marche, met la LED du bouton
  en surbrillance et inscrit l'appui dans `/run/spotysalon/bouton`, que
  lira le futur lecteur de radios (D-18, T20) ;
- écrit `ETAT=veille|marche` dans `/run/spotysalon/etat`, lu par
  `lcd-watcher` ;
- envoie l'état au Nano par la ligne du bouton BP1 (GPIO11 vers l'entrée
  A7), en trames avec somme de contrôle, répétées au moins toutes les 2 s.

Le Nano en déduit les LED de la face avant (M/A qui respire en veille,
toutes à niveau réduit en marche) et commande l'ampli par infrarouge :
allumage puis entrée VID3 au passage en marche, extinction au retour en
veille (D-13). Il n'envoie un code que si l'état change.

Après une mise sous tension, le boîtier attend d'abord l'heure juste et
le lancement de librespot (D-24) : `facade.py` n'envoie alors que des
trames `ATTENTE`, le Nano garde son animation d'attente, et M/A, BP2 à
BP4 et la lecture sont ignorés. Il passe ensuite en veille (D-12). En
marche, un délai sans lecture (pause, arrêt, librespot absent) le ramène
en veille, et le Nano éteint l'ampli (D-14) : 15 min par défaut, de 5 à
120 min ou « jamais » sur la page de réglage (D-19).

### 4. Alimentation et stockage

- Bloc Mean Well 5 V → carte d'interface. Le Nano est alimenté en
  permanence ; il met le Pi sous tension par l'IRF4905, environ 3 s après
  son propre démarrage. Le Pi est alimenté par la nappe GPIO, pas par son
  micro-USB.
- Aucun arrêt propre n'est prévu : une coupure du secteur coupe le Pi net.
  D'où la carte SD en lecture seule en usage normal (D-09) : système en
  surcouche en RAM, `/tmp` et journal en RAM, état vivant dans `/run`. La
  carte n'est écrite que lors d'une mise à jour, protection ouverte, et
  à l'enregistrement de la page de réglage (D-16, § 6).

### 5. Chien de garde de librespot

Librespot peut perdre sa liaison avec Spotify sans s'arrêter : systemd ne
le relance pas, et l'appareil ne répond plus dans Spotify (pannes du
19 déc. 2026, `docs/codex/09_PIEGES.md`). `raspotify-garde.timer` lance
chaque minute `raspotify-garde.sh` (root), qui relance raspotify sur l'un
de deux signes (D-24, D-26) :

- A : échecs `Websocket connection failed` en continu (20 en 3 min, dont 5
  dans la dernière minute), jamais dans les 5 min après un démarrage ;
- B : `Spirc shut down unexpectedly` écrit par le librespot en cours, il y
  a plus de 60 s.

Trois relances par heure au plus. Une relance coupe la lecture : il faut
la relancer depuis le téléphone. Détail : `03_LOGICIEL.md`.

### 6. Page de réglage

`http://raspotify.local` (port 80, réseau de la maison, sans mot de passe :
D-15, R10) règle le délai de retour en veille, le nom et le lien du flux des
stations de BP2 à BP4, et le volume de la radio ; stations et volume sont
enregistrés pour les radios (T20), que rien n'utilise encore. La page
tourne sous `cnuma` et dépose la demande en RAM ; un service root séparé,
déclenché par systemd, la revérifie et l'écrit dans
`/etc/spotysalon/reglages.json`, sur la couche réelle de la carte comme
dans la surcouche : seul écart admis à la lecture seule (D-16, D-19).
`facade.py` relit ce fichier quand il change.

## Services du Pi

| Service | Programme | Utilisateur | Rôle | Démarrage |
|---|---|---|---|---|
| `raspotify.service` | `/usr/bin/librespot` (paquet) | celui du paquet | récepteur Spotify Connect, appelle le hook | paquet Raspotify ; attend l'heure synchronisée (`raspotify.service.d/attente-heure.conf`, D-24) |
| `lcd-splash.service` | `lcd-splash.py` (`/opt/lcd-venv`) | root | écran `Demarrage` au plus tôt (une fois) | `sysinit.target`, avant `facade` et `lcd-watcher` |
| `facade.service` | `facade.py` (Python du système, `python3-libgpiod`) | `cnuma`, groupe `gpio` | veille / marche, liaison vers le Nano | `multi-user.target`, avant `lcd-watcher` |
| `lcd-watcher.service` | `lcd-watcher.py` (`/opt/lcd-venv`) | `cnuma`, groupe `i2c` | affichage | `multi-user.target` |
| `reglages-web.service` | `reglages.py web` (Python du système) | `cnuma`, seul droit ajouté : ouvrir le port 80 | page de réglage | `multi-user.target` |
| `reglages-sauver.path` → `reglages-sauver.service` | `reglages.py sauver` | root | copie des réglages sur la carte SD | à chaque demande déposée par la page |
| `raspotify-garde.timer` → `raspotify-garde.service` | `raspotify-garde.sh` | root | chien de garde de librespot | chaque minute, à partir de 5 min après le démarrage |

`spotify-event.sh` n'est pas un service : il est lancé par librespot à
chaque événement. `lcd-daemon.service` (ancienne génération) est désactivé
(D-03).

## Propriétaires des ressources (G2)

| Ressource | Seul propriétaire |
|---|---|
| sortie audio `hw:1,0` | `librespot` |
| écran, I2C `0x27` | `lcd-watcher` en marche ; `lcd-splash` seulement au démarrage, avant lui |
| GPIO17 (M/A), GPIO9, 10, 22 (BP2 à BP4), GPIO11 (liaison vers le Nano) | `facade.py` |
| `/run/librespot/` | écrit par le hook ; lu par `facade.py` et `lcd-watcher` |
| `/run/spotysalon/` | écrit par `facade.py` (`etat`, `bouton`) ; `lcd-watcher` y écrit seulement le repère `splash_vu`, `raspotify-garde.sh` le relevé de ses relances (`raspotify-garde`) |
| `/etc/spotysalon/reglages.json` | écrit par `reglages-sauver` seul ; lu par `facade.py` et la page |
| port TCP 80 | `reglages-web` |
| relance de `raspotify.service` | `raspotify-garde.sh` seul (D-24) |
| alimentation du Pi (D2), LED des boutons, LED infrarouge (D4) | programme du Nano |

Broches libres ou réservées, et points d'extension : `06_EVOLUTION.md`.

## Où sont les fichiers

| Emplacement | Contenu |
|---|---|
| `rootfs/` | fichiers installés sur le Pi, à leur chemin réel (P1) |
| `nano/` | programme permanent du Nano, téléversé depuis le PC |
| `tools/` | contrôles et déploiement lancés sur le PC ; `tools/pi/` et `tools/nano/` : diagnostics ponctuels |
| `docs/codex/` | contexte, décisions, invariants, procédures, pièges |
