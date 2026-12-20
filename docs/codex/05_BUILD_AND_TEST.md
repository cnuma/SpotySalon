# 05 — Contrôles, déploiement et tests

## Contrôles sur le PC

Avant toute livraison (G7), depuis la racine du dépôt :

```powershell
powershell -ExecutionPolicy Bypass -File tools\check.ps1
```

Il enchaîne `git diff --check`, l'absence de CR dans `rootfs/` et `tools/`
(P5), `bash -n` sur les scripts shell, la compilation des scripts Python (sans
écrire de `__pycache__`) et l'analyse des scripts PowerShell ; code de sortie
1 au moindre KO. Les nouveaux fichiers non ignorés sont contrôlés aussi. Le
hook se simule
sur le PC en le faisant écrire dans un dossier temporaire
(`sed "s|/run/librespot|<dossier>|"`) et en lui passant les variables de
librespot (`PLAYER_EVENT`, `NAME`, `POSITION_MS`…).

## Récupération depuis le Pi

Les fichiers de `/etc/raspotify/conf` ne sont lisibles que par root : on les
regroupe d'abord dans une archive sur le Pi, puis on la copie sur le PC.

```bash
# sur le Pi
sudo tar czf ~/pi-etat.tgz -C / <chemins sans le / initial>
sudo chown cnuma: ~/pi-etat.tgz
```

```powershell
# sur le PC
scp cnuma@<HOTE_PI>:pi-etat.tgz transfert\
```

`transfert/` est ignoré par Git ; les fichiers sont recopiés à la main dans
`rootfs/`, après relecture (G9 : aucun identifiant).

## Déploiement

```powershell
# depuis la racine du dépôt, sur la branche à déployer
powershell -ExecutionPolicy Bypass -File tools\deploy.ps1 -Hote <HOTE_PI>
# comparer le Pi au dépôt, sans rien installer (P1)
powershell -ExecutionPolicy Bypass -File tools\deploy.ps1 -Hote <HOTE_PI> -Verifier
# préparer le paquet sur le PC seulement
powershell -ExecutionPolicy Bypass -File tools\deploy.ps1 -Simulation
```

`deploy.ps1` (T04) :

1. lance `tools/check.ps1` et s'arrête au moindre KO ;
2. calcule l'identité du déploiement (G5) : `VERSION`, SHA court du commit,
   suffixé `+modif` si des fichiers ne sont pas commités ;
3. prépare un paquet : les fichiers déployés, leur manifeste (mode, chemin,
   sha256), `cnuma-release` et `tools/deploy-install.sh` ;
4. le copie sur le Pi (`scp`), puis lance `sudo bash install.sh install`
   (`ssh -t`) et efface le paquet. Le mot de passe peut être demandé deux
   fois, plus celui de `sudo`.

Sur le Pi, `deploy-install.sh` installe seulement les fichiers qui ont changé,
sauvegarde chaque fichier remplacé dans
`/var/backups/spotysalon/<date-heure>/`, recharge systemd si une unité a
changé (`systemd-analyze verify` sur chaque unité), redémarre `lcd-watcher`
si le watcher ou son unité a changé (et `facade` si le sien a changé, v1.2), contrôle le sha256 de chaque fichier
installé, puis écrit `/etc/cnuma-release` seulement si tout est conforme. Il
ne touche jamais à `raspotify.service` (P2) et ne lance pas le splash (G2).

Fichiers déployés : `spotify-event.sh`, `lcd-watcher.py`, `lcd-splash.py`,
`facade.py`, `lcd-watcher.service`, `lcd-splash.service`, `facade.service`
(`deploy.ps1` v1.1) ; ceux de la page de réglage (v1.2) ; `raspotify-garde.sh`,
`raspotify-garde.service`, `raspotify-garde.timer` et
`raspotify.service.d/attente-heure.conf` (v1.3, D-24 : `deploy-install.sh`
v1.4 active le timer, contrôle `raspotify.service` avec son complément, ne
le relance pas). `deploy-install.sh` v1.2 réactive chaque unité modifiée
(`systemctl reenable`, selon sa section `[Install]` : `lcd-splash` passe de
`multi-user.target` à `sysinit.target`) et redémarre `facade` si `facade.py`
ou son unité a changé, avant `lcd-watcher`. Depuis T18 et T20
(`deploy.ps1` v1.3, `deploy-install.sh` v1.4) : aussi `reglages.py` et ses
trois unités, `radio.py` et `radio.service` ; `radio` est redémarré si
l'un des deux a changé. Restent hors déploiement, avec
une procédure à la main écrite ici : `/etc/raspotify/conf` et
`/etc/asound.conf` (y toucher coupe le son), `tmp.mount` (exige un
redémarrage du Pi, T11), et l'ancienne génération
`lcd-daemon` (ménage T09). Retour arrière : réinstaller avec `sudo install`
les fichiers de `/var/backups/spotysalon/<date-heure>/`, puis
`sudo systemctl restart lcd-watcher`.

Format de `/etc/cnuma-release`, lu par le splash :

```text
#cNumaProd
VERSION=v1.6.0
SHA=79a5557
BUILD_DATE=2026-12-17T19:44:10+01:00
```

Les procédures à la main ci-dessous (T03, T12) sont celles appliquées avant
`deploy.ps1` ; elles restent valables pour un Pi sans accès SSH depuis le PC.
Toute procédure donnée dans la conversation est reportée ici ou dans le
README de la fonction (G11).

## Installation de la chaîne d'affichage (T03)

Procédure appliquée le 17 décembre 2026, à rejouer sur un Pi réinstallé
(prérequis : I2C activé, `/opt/lcd-venv` avec RPLCD et unidecode, utilisateur
`cnuma` dans le groupe `i2c`).

```powershell
# sur le PC, depuis la racine du dépôt
scp rootfs/usr/local/bin/spotify-event.sh rootfs/etc/systemd/system/lcd-watcher.service cnuma@<HOTE_PI>:~
```

```bash
# sur le Pi
sudo cp /usr/local/bin/spotify-event.sh /usr/local/bin/spotify-event.sh.v1.3
sudo cp /etc/raspotify/conf /etc/raspotify/conf.bak
sudo install -m 755 ~/spotify-event.sh /usr/local/bin/spotify-event.sh
sudo install -m 644 ~/lcd-watcher.service /etc/systemd/system/lcd-watcher.service
sudo grep -q '^LIBRESPOT_ONEVENT=' /etc/raspotify/conf \
  || echo 'LIBRESPOT_ONEVENT=/usr/local/bin/spotify-event.sh' | sudo tee -a /etc/raspotify/conf
sudo systemctl disable --now lcd-daemon
sudo systemctl daemon-reload
sudo systemctl enable --now lcd-watcher
sudo systemctl restart raspotify
# si /run/librespot a été créé par un hook antérieur à la v1.4 :
sudo chmod 755 /run/librespot; sudo chmod 644 /run/librespot/*
```

Contrôle : lancer un morceau sur `SpotiPi - Salon`, puis
`cat /run/librespot/meta.env` et les tests A du cahier.

## Installation de l'écran de repos (T12)

Hook v1.5 et watcher v1.4 ; rien d'autre ne change (configuration de
Raspotify et unités inchangées).

```powershell
# sur le PC, depuis la racine du dépôt
scp rootfs/usr/local/bin/spotify-event.sh rootfs/usr/local/bin/lcd-watcher.py cnuma@<HOTE_PI>:~
```

```bash
# sur le Pi
sudo cp /usr/local/bin/spotify-event.sh /usr/local/bin/spotify-event.sh.v1.4
sudo cp /usr/local/bin/lcd-watcher.py /usr/local/bin/lcd-watcher.py.v1.3
sudo install -m 755 ~/spotify-event.sh /usr/local/bin/spotify-event.sh
sudo install -m 755 ~/lcd-watcher.py /usr/local/bin/lcd-watcher.py
sudo systemctl restart lcd-watcher
```

Le hook est relu par librespot à chaque événement : pas de redémarrage de
Raspotify, la musique n'est pas coupée. Retour arrière : réinstaller les
fichiers `.v1.4` / `.v1.3` de la même façon.

## Passage de /tmp en RAM (T11)

Librespot télécharge chaque morceau dans `/tmp`, sur la carte SD tant que
`/tmp` n'est pas monté à part (G3). `rootfs/etc/systemd/system/tmp.mount` est
la copie exacte de `/usr/share/systemd/tmp.mount` livré par systemd sur le Pi
(relevé du 17 déc. 2026) : `/tmp` en tmpfs, taille maximale 50 % de la RAM
(environ 450 Mo), occupée seulement par ce qui est écrit. La limite n'est pas
réduite : un long podcast dépasse 200 Mo dans `/tmp`.

```powershell
# sur le PC, depuis la racine du dépôt
scp rootfs/etc/systemd/system/tmp.mount cnuma@<HOTE_PI>:~
```

```bash
# sur le Pi
sudo install -m 644 ~/tmp.mount /etc/systemd/system/tmp.mount
sudo systemd-analyze verify /etc/systemd/system/tmp.mount
sudo systemctl daemon-reload
sudo systemctl enable tmp.mount
sudo reboot
```

Ne pas lancer `systemctl start tmp.mount` en marche : le montage cacherait le
`/tmp` privé que librespot utilise et couperait la lecture ; le redémarrage
(une coupure de la musique) est le seul passage propre. Le contenu de `/tmp`
est effacé à chaque démarrage. Retour arrière :
`sudo systemctl disable tmp.mount && sudo rm /etc/systemd/system/tmp.mount && sudo systemctl daemon-reload && sudo reboot`.

## Audit des écritures sur la carte SD (T15)

`tools/pi/audit-ecritures-sd.sh` (lecture seule, rien n'est installé) fait
l'inventaire de ce qui peut écrire (protection lecture seule, échange,
journal, minuteries), puis mesure le compteur d'écriture de la carte
(`/sys/block/mmcblk0/stat`) pendant N minutes, avec une barre de progression
et un point intermédiaire par minute ; le bilan donne les Ko écrits, les
processus qui ont écrit et les fichiers modifiés. Lancer pendant la lecture
(usage normal) ; il se copie dans `/tmp`, en RAM, pour ne pas écrire lui-même
sur la carte.

```powershell
# sur le PC, depuis la racine du dépôt
scp tools/pi/audit-ecritures-sd.sh cnuma@<HOTE_PI>:/tmp/
ssh -t cnuma@<HOTE_PI> "sudo bash /tmp/audit-ecritures-sd.sh 15"
```

## Carte SD en lecture seule (T15, D-09)

Activation, une seule fois. L'activation de la protection peut installer le
paquet `overlayroot` et reconstruire l'image de démarrage (quelques minutes,
accès internet nécessaire) ; le redémarrage coupe la musique.

```bash
# sur le Pi
# 0) contrôle : les deux fonctions doivent exister (attendu : 2 ou plus)
grep -cE '^(enable_overlayfs|enable_bootro)\(\)' /usr/bin/raspi-config
# 1) écrivains inutiles en lecture seule
sudo dphys-swapfile swapoff
sudo dphys-swapfile uninstall
sudo systemctl disable dphys-swapfile
sudo systemctl disable apt-daily.timer apt-daily-upgrade.timer man-db.timer
# 2) protection du système, puis de la partition de démarrage
sudo raspi-config nonint enable_overlayfs
sudo raspi-config nonint enable_bootro
sudo reboot
```

Contrôle : `findmnt -n -o FSTYPE /` donne `overlay` ;
`sudo raspi-config nonint get_overlay_now` donne `0` ; puis l'audit
(`audit-ecritures-sd.sh`) doit montrer 0 Ko écrit.

Mise à jour avec la protection (déploiement ou mise à jour du système) :

```bash
# sur le Pi : ouvrir l'écriture du système
sudo raspi-config nonint disable_overlayfs
sudo reboot
# après le redémarrage : attendu ext4 puis 1 ; si overlay, ne pas déployer
findmnt -n -o FSTYPE /
sudo raspi-config nonint get_overlay_now
```

Cela suffit pour `tools\deploy.ps1 -Hote <HOTE_PI>` depuis le PC : il
n'écrit rien sur la partition de démarrage. Pour une mise à jour du système
(`apt`, qui peut remplacer le noyau sur la partition de démarrage), ouvrir
aussi la partition de démarrage, une fois la surcouche inactive :

```bash
# sur le Pi, surcouche déjà inactive
sudo raspi-config nonint disable_bootro
sudo reboot
```

Lancé alors que la surcouche est active, `disable_bootro` refuse
(« Overlay in use; cannot update fstab ») : relevé du 17 déc. 2026 (S11).
`deploy-install.sh` v1.1 refuse d'installer tant que `/` est en overlay
(code 3) : un fichier installé dans la surcouche en RAM serait perdu au
redémarrage. Ensuite :

```bash
# sur le Pi : refermer
sudo raspi-config nonint enable_overlayfs
sudo raspi-config nonint enable_bootro
sudo reboot
```

Retour arrière complet : ouvrir l'écriture comme ci-dessus, puis
`sudo systemctl enable dphys-swapfile apt-daily.timer apt-daily-upgrade.timer man-db.timer`
et `sudo dphys-swapfile setup && sudo dphys-swapfile swapon`. Si le Pi ne
redémarre plus après l'activation : retirer `overlayroot=tmpfs` de
`cmdline.txt` sur la carte SD, depuis le PC.

## Arduino Nano : sauvegarde et diagnostic (T16)

Depuis le 20 déc. 2026, le Nano en place est un **clone CH340 à ATmega328P,
ancien chargeur** (57600 bauds, `cpu=atmega328old`, `-p atmega328p -b 57600`
pour avrdude) ; avant, c'était le **Nano d'origine, clone CH340 à ATmega168** (19200
bauds), programmé depuis le PC par l'IDE Arduino (carte « Arduino Nano »,
processeur **« ATmega168 »**) ; il porte `nano/spotysalon-nano` depuis le
18 déc. 2026, son programme d'origine est dans `nano/origine/`. Pour un
clone ATmega328P à ancien chargeur (essayés hors de la carte) : processeur
« ATmega328P (Old Bootloader) », 57600 bauds, `cpu=atmega328old` dans les
commandes ci-dessous (avec « ATmega328P », le téléversement échoue en
`not in sync`). Précautions :

- brancher le câble USB **boîtier sous tension** : sinon le PC alimente le
  réseau +5V de la carte (LED, et le Mean Well à l'envers par F1) ;
- chaque ouverture du port série ou téléversement redémarre le Nano : D2
  retombe et **le Pi est coupé** (protection lecture seule active, D-09) ;
- baisser le volume de l'ampli (la masse du PC rejoint celle du boîtier).

1) Sauvegarde du programme d'un Nano avant tout téléversement (le source
est perdu ; seule l'image peut être relue). Fait le 18 déc. 2026 pour le
Nano d'origine (ATmega168, `nano/origine/nano-origine.hex`) ; pour un
ATmega328P à ancien chargeur : `-p atmega328p -b 57600`. Le numéro de port
(`COMn`) se lit dans l'IDE, menu Outils > Port :

```powershell
# sur le PC, depuis la racine du dépôt
$avr = Get-ChildItem "$env:LOCALAPPDATA\Arduino15\packages\arduino\tools\avrdude" -Directory | Select-Object -Last 1
& "$($avr.FullName)\bin\avrdude.exe" -C "$($avr.FullName)\etc\avrdude.conf" -p atmega168 -c arduino -P COMn -b 19200 -U flash:r:transfert\nano-origine.hex:i
```

Si avrdude signale une signature différente (`0x1e940b` : ATmega168P ou
168PA, marquage de la puce), remplacer `-p atmega168` par `-p atmega168p` ;
en cas d'échec de synchronisation, essayer `-b 57600` puis `-b 115200`
(chargeur remplacé sur certains clones). Retour au programme d'origine :
`-U flash:w:…` avec une image **réduite à la zone du programme** (adresses
sous `0x3800` sur le 168, `0x7800` sur le 328) : l'image lue contient aussi
le chargeur, et l'écrire telle quelle échoue à 99 % puis bloque le chargeur
(`09_PIEGES.md`, 20 déc. 2026). Plus simple : recompiler la version voulue
depuis Git et la téléverser (point 3).

2) Diagnostic : ouvrir `tools/nano/diag-boutons/diag-boutons.ino` dans l'IDE,
téléverser, ouvrir le moniteur série à 115200 bauds. Le Pi est alimenté en
permanence (D2 à 1) ; la LED du bouton ne respire plus. Appuyer une fois sur
chaque bouton, en notant lequel : le programme affiche la ligne JP1, l'entrée
du Nano et la tension (attendu vers 5 000 mV si le commun est le +5V). Taper
`1` à `6` puis Entrée allume la seule LED n : noter laquelle s'allume sur la
face avant. Tant que le programme définitif n'est pas téléversé, le boîtier
reste dans cet état (Pi toujours alimenté).

Compilation de contrôle sur le PC, sans Nano branché :

```powershell
& "$env:LOCALAPPDATA\Programs\Arduino IDE\resources\app\lib\backend\resources\arduino-cli.exe" compile --fqbn arduino:avr:nano:cpu=atmega168 tools\nano\diag-boutons
```

3) Programme permanent (`nano/spotysalon-nano`, protocole dans
`nano/README.md`) : compiler puis téléverser, depuis la racine du dépôt (le
moniteur série de l'IDE doit être fermé) :

```powershell
$cli = "$env:LOCALAPPDATA\Programs\Arduino IDE\resources\app\lib\backend\resources\arduino-cli.exe"
& $cli compile --fqbn arduino:avr:nano:cpu=atmega168 --upload -p COMn nano\spotysalon-nano
```

Sur l'ATmega168, v1.5 occupe 5 422 octets sur 14 336 et 273 octets de
mémoire vive sur 1 024 ; v1.10 (infrarouge) 7 694 octets et 344 octets
(compilations du 18 déc. 2026) ; v1.11 (liaison filaire) 8 128 octets et
349 octets, boucle de `salveIr` toujours à 28 cycles (19 déc. 2026) ;
v1.12 (attente de l'heure) 8 546 octets et 377 octets, boucle de `salveIr`
identique (20 déc. 2026), mêmes tailles et même boucle pour
`cpu=atmega328old`.

Contrôle de la porteuse infrarouge (v1.10), sans appareil de mesure :
désassembler `salveIr` et compter les cycles d'un tour de boucle (attendu
421, soit 38,0 kHz à 16 MHz) :

```powershell
$cli = "$env:LOCALAPPDATA\Programs\Arduino IDE\resources\app\lib\backend\resources\arduino-cli.exe"
& $cli compile --fqbn arduino:avr:nano:cpu=atmega168 --output-dir transfert\nano-build nano\spotysalon-nano
$gcc = Get-ChildItem "$env:LOCALAPPDATA\Arduino15\packages\arduino\tools\avr-gcc" -Directory | Select-Object -Last 1
& "$($gcc.FullName)\bin\avr-objdump.exe" -d transfert\nano-build\spotysalon-nano.ino.elf | Select-String -Context 0,40 '<_Z7salveIrj>:'
```

Attendu à la mise sous tension : chenillard, puis double clignotement de
M/A tant que le service du Pi n'envoie rien. Le port série peut parfois être
lu sans redémarrer le Nano si le programme qui l'ouvre laisse DTR inactif
(par exemple `System.IO.Ports.SerialPort` de PowerShell, `DtrEnable` à faux,
sa valeur par défaut), mais pas toujours : une ouverture de ce type l'a
redémarré le 20 déc. 2026 (`09_PIEGES.md`) ; le moniteur de l'IDE, lui, le
redémarre toujours.

## Délai de la veille automatique réduit pour un test (T24, D-14)

Réglage provisoire, en RAM (`/run`), perdu au redémarrage : le fichier
installé n'est pas modifié (P1). Le redémarrage de `facade` ramène le
boîtier en veille (D-12), donc éteint l'ampli.

Deux blocs à lancer séparément, le second seulement après le test : collés
ensemble, le délai de 60 s est retiré une seconde après avoir été posé
(relevé du 18 déc. 2026).

```bash
# bloc A, sur le Pi : délai de 60 s ; attendu Environment=FACADE_INACTIVITE_S=60
sudo mkdir -p /run/systemd/system/facade.service.d
printf '[Service]\nEnvironment=FACADE_INACTIVITE_S=60\n' | sudo tee /run/systemd/system/facade.service.d/test.conf
sudo systemctl daemon-reload && sudo systemctl restart facade
systemctl show facade -p Environment
```

```bash
# bloc B, après le test : retour au délai de 15 min
sudo rm /run/systemd/system/facade.service.d/test.conf
sudo systemctl daemon-reload && sudo systemctl restart facade
```

## Page de réglage (T18, D-15, D-16, D-19)

Installée par `deploy.ps1` (v1.2), protection ouverte comme pour tout
déploiement : `reglages.py`, `reglages-web.service`,
`reglages-sauver.service`, `reglages-sauver.path`. `deploy-install.sh`
v1.3 active `reglages-web` et `reglages-sauver.path` et les redémarre s'ils
ont changé ; `reglages-sauver.service` n'est lancé que par le `.path`.
`/etc/spotysalon/reglages.json` n'est jamais déployé : sans lui, 15 min et
stations vides.

```bash
# sur le Pi : état de la page et du dernier enregistrement
systemctl status reglages-web reglages-sauver.path --no-pager -n 5
ss -ltnp | grep ':80 '
journalctl -u reglages-web -u reglages-sauver -b --no-pager -n 30
cat /run/reglages-sauver/resultat
cat /etc/spotysalon/reglages.json
findmnt -n -o OPTIONS /media/root-ro     # attendu : ro,relatime
```

Enregistrement, protection active : demande déposée en RAM par la page
(`/run/reglages-web/demande.json`), puis `reglages-sauver` (root) la
revérifie, remonte `/media/root-ro` en écriture, écrit
`/etc/spotysalon/reglages.json` (temporaire, `fsync`, renommage), vide le
cache (`echo 2 > /proc/sys/vm/drop_caches`, sinon la couche refuse de
repasser en lecture seule : `09_PIEGES.md`), la remonte en lecture seule
et vérifie, puis écrit la même copie sous `/`. Protection inactive : copie
sous `/` seulement.

Si la page annonce « la carte est restée ouverte en écriture » :
`findmnt -n -o OPTIONS /media/root-ro` ; si `rw`, `sudo reboot` (le
démarrage remonte la couche en lecture seule ; les réglages sont déjà
écrits).

Sur le PC : `python tools/test_reglages.py . <dossier temporaire vide>`
(page sur 127.0.0.1, sauvegarde sur une fausse couche ; depuis v1.5, page
d'accueil avec faux fichiers d'état et faux `amixer`, `REGLAGES_AMIXER`).

Page d'accueil (T38, D-29) : `http://raspotify.local/`, réglages sur
`http://raspotify.local/reglages`. Le déploiement change `reglages.py`,
`facade.py`, le hook et `reglages-web.service` : `deploy-install.sh`
redémarre `reglages-web` et `facade` ; **le redémarrage de `facade` remet
le boîtier en veille (D-12), donc éteint l'ampli** ; le hook est relu par
librespot au prochain événement, sans coupure. Au redémarrage de
`reglages-web`, le volume général passe à −30 dB si rien ne joue (D-30) :
déployer musique arrêtée le met donc à −30 dB tout de suite. Contrôles sur le Pi :

```bash
systemctl status reglages-web facade --no-pager -n 5
ps -o user,group,supgrp,args -C python3 | grep reglages   # attendu : audio
amixer -c 1 sget 'D10s '                                  # volume général
grep COVER_URL /run/librespot/meta.env                    # après un changement de morceau
cat /run/reglages-web/appui 2>/dev/null                   # dernier appui de la page
journalctl -u reglages-web -u facade -b --no-pager -n 30 | grep -E 'page|appui|volume'
```

## Essai du mélangeur dmix (T20, D-20)

`tools/pi/essai-dmix.sh` : protection lecture seule active seulement (il
refuse sinon). Il pose en RAM un `/etc/asound.conf` à mélangeur `dmix`
(44,1 kHz, la fréquence de Spotify) et installe `mpg123` en RAM, redémarre
`raspotify` une fois (coupure de la musique), puis guide trois cas :
Spotify seul, radio par-dessus Spotify, radio seule puis Spotify lancé du
téléphone (le cas qui fait planter librespot sans mélangeur,
`09_PIEGES.md`). Le prochain redémarrage remet tout comme avant.

```powershell
# sur le PC, depuis la racine du dépôt
scp tools/pi/essai-dmix.sh cnuma@<HOTE_PI>:/tmp/
ssh -t cnuma@<HOTE_PI> "bash /tmp/essai-dmix.sh"
```

## Radios en direct (T20, D-17, D-20)

Prérequis, une seule fois, protection ouverte (`/` en `ext4`, voir « Carte
SD en lecture seule ») et accès internet : le lecteur `mpg123` (9 paquets,
environ 4 Mo) et `/etc/asound.conf` (mélangeur `dmix`, réglage de volume
« Spotify » et périphérique « radio », D-20, D-28 ; `radio.py` v1.1 refuse
de jouer sans `dmix` ni `pcm.radio`). Le Pi installé avant D-28 (dmix
seul) doit recevoir le nouveau `asound.conf` de la même façon. Contrôle
du réglage, après une première lecture Spotify : `amixer -c 1 sget
Spotify`. Changer
`asound.conf` exige un redémarrage de Raspotify : **coupure de la
musique**. Ordre : ouvrir la protection, ces deux étapes, `deploy.ps1`,
refermer la protection.

```powershell
# sur le PC, depuis la racine du dépôt
scp rootfs/etc/asound.conf cnuma@<HOTE_PI>:~
```

```bash
# sur le Pi, protection ouverte (attendu : ext4)
findmnt -n -o FSTYPE /
sudo apt-get update
sudo apt-get install -y --no-install-recommends mpg123
sudo cp /etc/asound.conf /etc/asound.conf.avant-dmix
sudo install -m 644 ~/asound.conf /etc/asound.conf
sudo systemctl restart raspotify
```

Puis `tools\deploy.ps1 -Hote <HOTE_PI>` (installe et démarre `radio`), puis
refermer la protection. Retour arrière du mélangeur, protection ouverte :
`sudo install -m 644 /etc/asound.conf.avant-dmix /etc/asound.conf && sudo
systemctl restart raspotify` ; sans `dmix`, `radio.py` refuse de jouer
(message « melangeur absent »).

Liens de flux : MP3 seulement, lien direct (`…-midfi.mp3` pour Radio
France) ; la page refuse `.aac`, `.m3u8`, `.pls`… (D-20). Un réglage déjà
enregistré avec un lien `.aac` reste affiché pour être corrigé. La page
(v1.4, D-21) fait décoder chaque lien par `mpg123 -v -t -n 40` (sans son,
12 s au plus) automatiquement, au chargement et pendant la saisie
(`/tester`), et à chaque enregistrement (lien illisible refusé) ; journal :
`lien testé : lisible|illisible : <lien>`. À la main sur le Pi :
`mpg123 -v -t -n 40 http://icecast.radiofrance.fr/franceinter-midfi.mp3`.

```bash
# sur le Pi : état de la radio
systemctl status radio --no-pager -n 10
journalctl -u radio -b --no-pager -n 30
cat /run/spotysalon-radio/etat
cat /proc/asound/card1/pcm0p/sub0/hw_params   # attendu : rate 44100, buffer_size 8192
ps -o pid,%cpu,rss,etime,args -C mpg123,librespot
```

Sur le PC : `python tools/test_radio.py . <dossier temporaire vide>` (faux
`mpg123`), `python tools/test_watcher.py . <dossier temporaire vide>`
(faux écran).

## Contrôle de la configuration de Raspotify (D-22)

`/etc/raspotify/conf` est hors déploiement : il se modifie à la main sur le
Pi (y toucher redémarre librespot et coupe la musique), puis le fichier du
dépôt est mis à jour pour le suivre. Contrôles en lecture seule, sans
afficher d'identifiant :

```bash
# sur le Pi : réglages actifs dans /etc (surcouche en RAM) et sur la carte
sudo grep -nE '^#?LIBRESPOT_(BITRATE|FORMAT|DEVICE|ENABLE_VOLUME_NORMALISATION)=' \
  /etc/raspotify/conf /media/root-ro/etc/raspotify/conf
# paramètres réellement chargés par librespot depuis le dernier démarrage
journalctl -u raspotify -b --no-pager | grep -iE 'bitrate|format|normalis|device' | tail -n 20
```

Attendu (D-22) : `LIBRESPOT_BITRATE=320`, `LIBRESPOT_FORMAT=S32`,
`#LIBRESPOT_ENABLE_VOLUME_NORMALISATION=` et `#LIBRESPOT_DEVICE=`, identiques
dans les deux fichiers. Si `/media/root-ro` diffère de `/etc`, la
modification est restée en RAM et disparaîtra au redémarrage.

## Attente de l'heure et chien de garde de Raspotify (T33, D-24)

Fichiers déployés par `deploy.ps1` v1.3, protection ouverte comme pour tout
déploiement (« Mise à jour avec la protection » ci-dessus). Le complément de
`raspotify.service` ne s'applique qu'au démarrage suivant : le redémarrage
qui referme la protection suffit.

Contrôle préalable, en lecture seule, musique non coupée :

```bash
# sur le Pi : unité du paquet (pas d'ExecStartPre existant ?) et témoin
# de synchronisation de systemd-timesyncd (attendu : le fichier existe)
systemctl cat raspotify --no-pager
ls -l /run/systemd/timesync/synchronized
timedatectl | grep -i synchron
```

Cycle complet :

```bash
# 1) sur le Pi : ouvrir l'écriture ; après le redémarrage : ext4 puis 1
sudo raspi-config nonint disable_overlayfs
sudo reboot
findmnt -n -o FSTYPE /
sudo raspi-config nonint get_overlay_now
```

```powershell
# 2) sur le PC, depuis la racine du dépôt, sur la branche à déployer
powershell -ExecutionPolicy Bypass -File tools\deploy.ps1 -Hote <HOTE_PI>
```

```bash
# 3) sur le Pi : contrôles (H2), puis refermer
systemctl cat raspotify --no-pager | tail -n 12
systemctl list-timers raspotify-garde.timer --no-pager
sudo raspi-config nonint enable_overlayfs
sudo raspi-config nonint enable_bootro
sudo reboot
```

Après le redémarrage (H3) :

```bash
# ordre des événements : synchronisation de l'heure, puis librespot, puis
# fin de l'attente de facade
journalctl -b --no-pager -u systemd-timesyncd -u raspotify -u facade | head -n 40
systemctl status raspotify --no-pager -n 5
```

État du chien de garde et relances :

```bash
systemctl list-timers raspotify-garde.timer --no-pager
journalctl -u raspotify-garde -b --no-pager
cat /run/spotysalon/raspotify-garde 2>/dev/null   # une ligne par relance
```

Relance à la main (même effet que le chien de garde) :
`sudo systemctl restart raspotify`. Retour arrière : ouvrir l'écriture, puis
`sudo systemctl disable --now raspotify-garde.timer`,
`sudo rm -r /etc/systemd/system/raspotify.service.d /etc/systemd/system/raspotify-garde.* /usr/local/bin/raspotify-garde.sh`,
réinstaller `facade.py` v1.3 depuis `/var/backups/spotysalon/<date-heure>/`,
`sudo systemctl daemon-reload`, refermer.

Sur le PC : `python tools/test_facade.py . <dossier vide>` et
`bash tools/test_raspotify_garde.sh . <dossier vide>` (H1, H13).

Depuis la v1.1 (D-26), le chien de garde relance aussi 60 s après
`Spirc shut down unexpectedly` écrit par le librespot en cours. Pour le
vérifier en panne :
`journalctl _PID=$(systemctl show raspotify -p MainPID --value) --no-pager | grep Spirc`.

## Tests sur le Pi

```bash
systemd-analyze verify /etc/systemd/system/<service>.service
systemctl status <service> --no-pager -n 20
journalctl -u <service> -b --no-pager -n 50
cat /run/librespot/meta.env
vcgencmd get_throttled
```

Les cas de la vérification fonctionnelle (`AGENTS.md`) sont dans le cahier de
tests.
