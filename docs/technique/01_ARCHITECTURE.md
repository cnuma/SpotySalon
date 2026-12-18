# 01 — Architecture

Le boîtier rend Spotify Connect à un ampli hi-fi sans réseau. Il réunit un
Raspberry Pi 3B (lecture, écran, logique veille / marche), un Arduino Nano
(alimentation du Pi, LED de la face avant, télécommande infrarouge de
l'ampli) et un DAC USB. Détail du matériel : `02_MATERIEL.md` (à venir) et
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
    end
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
- Rien de ce que le dépôt ajoute ne redémarre ni ne reconfigure
  `raspotify.service` ; sa configuration (`/etc/raspotify/conf`) est hors du
  déploiement automatique.

### 2. Affichage

`librespot` appelle `spotify-event.sh` à chaque événement de lecture
(`LIBRESPOT_ONEVENT`). Le hook écrit l'état courant en RAM dans
`/run/librespot/meta.env` (titre, artiste, volume, position, état, numéro
du processus librespot) et rend la main aussitôt (G1, P2). `lcd-watcher`
relit ce fichier toutes les 0,5 s et n'écrit sur l'écran que ce qui change.

| Situation | Écran |
|---|---|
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

Après une mise sous tension, le boîtier démarre en veille (D-12). En
marche, 15 min sans lecture (pause, arrêt, librespot absent) le ramènent
en veille, et le Nano éteint l'ampli (D-14).

### 4. Alimentation et stockage

- Bloc Mean Well 5 V → carte d'interface. Le Nano est alimenté en
  permanence ; il met le Pi sous tension par l'IRF4905, environ 3 s après
  son propre démarrage. Le Pi est alimenté par la nappe GPIO, pas par son
  micro-USB.
- Aucun arrêt propre n'est prévu : une coupure du secteur coupe le Pi net.
  D'où la carte SD en lecture seule en usage normal (D-09) : système en
  surcouche en RAM, `/tmp` et journal en RAM, état vivant dans `/run`. La
  carte n'est écrite que lors d'une mise à jour, protection ouverte.

## Services du Pi

| Service | Programme | Utilisateur | Rôle | Démarrage |
|---|---|---|---|---|
| `raspotify.service` | `/usr/bin/librespot` (paquet) | celui du paquet | récepteur Spotify Connect, appelle le hook | paquet Raspotify |
| `lcd-splash.service` | `lcd-splash.py` (`/opt/lcd-venv`) | root | éteint l'écran au plus tôt (une fois) | `sysinit.target`, avant `facade` et `lcd-watcher` |
| `facade.service` | `facade.py` (Python du système, `python3-libgpiod`) | `cnuma`, groupe `gpio` | veille / marche, liaison vers le Nano | `multi-user.target`, avant `lcd-watcher` |
| `lcd-watcher.service` | `lcd-watcher.py` (`/opt/lcd-venv`) | `cnuma`, groupe `i2c` | affichage | `multi-user.target` |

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
| `/run/spotysalon/` | écrit par `facade.py` (`etat`, `bouton`) ; `lcd-watcher` y écrit seulement le repère `splash_vu` |
| alimentation du Pi (D2), LED des boutons, LED infrarouge (D4) | programme du Nano |

Broches libres ou réservées, et points d'extension : `06_EVOLUTION.md` (à
venir).

## Où sont les fichiers

| Emplacement | Contenu |
|---|---|
| `rootfs/` | fichiers installés sur le Pi, à leur chemin réel (P1) |
| `nano/` | programme permanent du Nano, téléversé depuis le PC |
| `tools/` | contrôles et déploiement lancés sur le PC ; `tools/pi/` et `tools/nano/` : diagnostics ponctuels |
| `docs/codex/` | contexte, décisions, invariants, procédures, pièges |
