# 05 — Contrôles, déploiement et tests

## Contrôles sur le PC

Avant toute livraison (G7) :

```powershell
git -c core.whitespace=cr-at-eol diff --check
# shell : syntaxe (Git Bash)
bash -n rootfs/usr/local/bin/spotify-event.sh
# Python : compilation
python -m py_compile rootfs/usr/local/bin/lcd-watcher.py
```

Un outil `tools/check.ps1` regroupera ces contrôles (T04). Le hook se simule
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

En attendant `tools/deploy.ps1` (T04), copie par `scp` puis installation
avec `sudo install` sur le Pi, en gardant une sauvegarde de chaque fichier
remplacé. Toute procédure donnée dans la conversation est reportée ici ou dans
le README de la fonction (G11).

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
