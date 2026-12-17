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
