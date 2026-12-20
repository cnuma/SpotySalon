#!/usr/bin/env bash
# -----------------------------------------------------------------------------
# Project   : SpotySalon - relevé de l'installation du Pi (T27)
# File      : releve-installation.sh   (outil ponctuel, rien n'est installé)
# Version   : v1.0
# Signature : #cNumaProd
# Usage     : depuis le PC (PowerShell, racine du dépôt) :
#   scp tools\pi\releve-installation.sh cnuma@<HOTE_PI>:/tmp/
#   ssh cnuma@<HOTE_PI> "bash /tmp/releve-installation.sh" |
#     Out-File -Encoding utf8 transfert\releve-installation.txt
# Sécurité  : lecture seule, sans sudo ; n'écrit rien (sortie à l'écran) ;
#   ne touche à aucun service. N'affiche ni adresse IP, ni nom de réseau
#   Wi-Fi, ni /etc/raspotify/conf (G9). Relire la sortie avant d'en
#   reporter quoi que ce soit dans le dépôt.
# Changelog : v1.0 système, nom d'hôte, utilisateur et groupes, config.txt et
#             cmdline.txt, I2C, paquets, dépôts apt, /opt/lcd-venv, services
#             activés, montages, type de liaison réseau.
# -----------------------------------------------------------------------------
set -u

titre() { printf '\n===== %s =====\n' "$1"; }
lance() { printf '$ %s\n' "$*"; "$@" 2>&1 || printf '(code %s)\n' "$?"; }
sans_commentaires() { grep -Ev '^[[:space:]]*(#|$)' "$1" 2>&1; }

titre "Date du relevé"
lance date -Iseconds

titre "Système"
lance cat /etc/os-release
lance cat /etc/debian_version
lance uname -a
printf 'Modèle : %s\n' "$(tr -d '\0' < /proc/device-tree/model 2>/dev/null || echo '?')"
lance cat /etc/rpi-issue

titre "Nom d'hôte, fuseau, langue"
lance hostname
lance cat /etc/hostname
lance timedatectl show -p Timezone -p NTP
lance localectl status
lance cat /etc/default/keyboard

titre "Utilisateurs et groupes"
lance id cnuma
lance getent passwd cnuma
for g in i2c gpio spi audio video sudo dialout; do lance getent group "$g"; done
printf 'Comptes avec un shell de connexion :\n'
getent passwd | awk -F: '$7 !~ /(nologin|false|sync)$/ {print "  " $1 " (" $6 ")"}'

titre "SSH"
lance systemctl is-enabled ssh
lance systemctl is-active ssh

titre "Démarrage : config.txt (sans commentaires)"
for f in /boot/firmware/config.txt /boot/config.txt; do
  [ -f "$f" ] && { printf -- '--- %s\n' "$f"; sans_commentaires "$f"; }
done

titre "Démarrage : cmdline.txt"
for f in /boot/firmware/cmdline.txt /boot/cmdline.txt; do
  [ -f "$f" ] && { printf -- '--- %s\n' "$f"; cat "$f"; }
done

titre "I2C"
lance ls -l /dev/i2c-1
lance sh -c 'lsmod | grep -i i2c'
lance sans_commentaires /etc/modules
lance ls /etc/modules-load.d

titre "Paquets clés"
dpkg-query -W -f='${Package}\t${Version}\t${db:Status-Abbrev}\n' \
  raspotify overlayroot cryptsetup python3-libgpiod gpiod i2c-tools \
  python3-venv python3-pip python3-smbus python3-smbus2 alsa-utils git \
  raspi-config dphys-swapfile 2>&1

titre "Paquets installés à la main (apt-mark showmanual)"
lance apt-mark showmanual

titre "Dépôts apt"
lance ls -l /etc/apt/sources.list.d
for f in /etc/apt/sources.list /etc/apt/sources.list.d/*; do
  [ -f "$f" ] && { printf -- '--- %s\n' "$f"; sans_commentaires "$f"; }
done

titre "Environnement Python de l'écran (/opt/lcd-venv)"
lance ls -ld /opt/lcd-venv
lance cat /opt/lcd-venv/pyvenv.cfg
lance /opt/lcd-venv/bin/python --version
lance /opt/lcd-venv/bin/python -m pip freeze --disable-pip-version-check
lance python3 --version
lance python3 -c 'import gpiod; print("gpiod", getattr(gpiod, "__version__", "?"))'

titre "Services"
lance systemctl get-default
lance systemctl list-unit-files --state=enabled --no-pager --no-legend
lance systemctl --failed --no-pager --no-legend

titre "Montages et carte SD"
lance findmnt -no SOURCE,FSTYPE,OPTIONS /
lance findmnt -no SOURCE,FSTYPE,OPTIONS /boot/firmware
lance findmnt -no SOURCE,FSTYPE,OPTIONS /tmp
lance lsblk -o NAME,SIZE,FSTYPE,LABEL,MOUNTPOINT
lance swapon --show
lance sans_commentaires /etc/fstab

titre "Liaison réseau (type seulement, sans adresse ni nom de réseau)"
if command -v nmcli >/dev/null; then
  lance nmcli -t -f DEVICE,TYPE,STATE device
else
  lance ls /sys/class/net
fi

titre "Fin du relevé"
