#!/usr/bin/env bash
# -----------------------------------------------------------------------------
# Project   : SpotySalon - essai du mélangeur dmix : Spotify et radio sur le
#             même DAC (T20, D-20)
# File      : essai-dmix.sh   (outil ponctuel, rien n'est installé sur la carte)
# Version   : v1.1
# Signature : #cNumaProd
# Usage     : copier dans /tmp (en RAM), puis, protection lecture seule active :
#             bash /tmp/essai-dmix.sh [lien_mp3]
#             GAIN=8000 bash /tmp/essai-dmix.sh     # radio plus basse
#             SEUL_C=1 bash /tmp/essai-dmix.sh      # étape C seule
#   Le script s'arrête à chaque étape et dit quoi faire au téléphone.
# Sécurité  : refuse de tourner si / n'est pas en overlay : asound.conf
#   modifié et mpg123 installé restent en RAM, et le prochain redémarrage
#   remet tout comme avant (retour arrière). Redémarre raspotify une fois si
#   asound.conf doit être changé (coupure de la musique).
# Changelog : v1.0 asound.conf avec dmix à 44,1 kHz, mpg123 en RAM ; A
#             Spotify seul, B radio par-dessus Spotify, C radio seule puis
#             Spotify lancé du téléphone (le cas qui faisait planter
#             librespot sans dmix, 09_PIEGES.md) ; bilan : erreurs du
#             journal, librespot relancé ou non, charge ;
#             v1.1 attente annoncée (l'étape B semblait bloquée),
#             SEUL_C=1 pour ne refaire que l'étape C.
# -----------------------------------------------------------------------------
set -u

URL="${1:-http://icecast.radiofrance.fr/franceinter-midfi.mp3}"
GAIN="${GAIN:-16000}"                     # échelle de mpg123 (32768 = plein)
LOG="/tmp/essai-dmix-mpg123.log"
STATUS="/proc/asound/card1/pcm0p/sub0"

etape() { read -rp ">>> $1, puis Entrée " </dev/tty; }
radio() {  # durée en s ; arrêt forcé au bout du temps
  timeout -s KILL "$1" mpg123 -q --rate 44100 -f "$GAIN" "$URL" >>"$LOG" 2>&1 &
}
pid_librespot() { systemctl show raspotify -p MainPID --value; }
attendre() { echo "... la radio s'arrête seule dans $1 s, ne rien toucher"; wait 2>/dev/null; echo "... fin de la radio"; }

echo "== 0. contrôles"
if [ "$(findmnt -n -o FSTYPE /)" != overlay ]; then
  echo "PROTECTION INACTIVE : essai annulé (la modification resterait sur la carte)"
  exit 1
fi

relancer=0
if ! grep -q dacpartage /etc/asound.conf; then
  [ -f /run/asound.conf.avant ] || sudo cp /etc/asound.conf /run/asound.conf.avant
  sudo tee /etc/asound.conf >/dev/null <<'CONF'
pcm.dacpartage {
  type dmix
  ipc_key 5571
  ipc_key_add_uid false
  ipc_perm 0666
  slave {
    pcm "hw:1,0"
    format S32_LE
    rate 44100
    channels 2
    period_size 1024
    buffer_size 8192
  }
}
pcm.!default {
  type plug
  slave.pcm "dacpartage"
}
ctl.!default {
  type hw
  card 1
}
CONF
  relancer=1
  echo "asound.conf : dmix posé (en RAM)"
else
  echo "asound.conf : dmix déjà en place"
fi

if ! command -v mpg123 >/dev/null; then
  sudo apt-get install -y -q --no-install-recommends mpg123 >/dev/null 2>&1
fi
mpg123 --version || { echo "mpg123 NON INSTALLÉ : essai annulé"; exit 1; }

if [ "$relancer" = 1 ]; then
  etape "La musique va être coupée environ 10 s (redémarrage de raspotify)"
  sudo systemctl restart raspotify
  sleep 10
fi

: >"$LOG"
debut="$(date '+%F %T')"
pid0="$(pid_librespot)"
echo "librespot : pid $pid0"

if [ "${SEUL_C:-0}" != 1 ]; then
  echo
  echo "== A. Spotify seul, à travers le mélangeur"
  etape "Lancer un morceau sur SpotiPi - Salon et écouter 20 s (son normal ?)"
  cat "$STATUS/hw_params"

  echo
  echo "== B. radio par-dessus Spotify, 20 s (les deux doivent s'entendre)"
  radio 20
  sleep 8
  ps -o pid,%cpu,rss,args -C mpg123,librespot
  attendre 12
fi

echo
etape "Mettre Spotify en PAUSE"
echo "== C. radio seule, 45 s ; relancer Spotify pendant qu'elle joue"
radio 45
sleep 4
grep owner_pid "$STATUS/status"
etape "Pendant la radio, relancer Spotify depuis le téléphone, attendre 15 s"
attendre "moins de 40"

echo
echo "== D. bilan"
pid1="$(pid_librespot)"
if [ "$pid1" = "$pid0" ]; then
  echo "librespot : jamais relancé pendant l'essai (pid $pid1) : OK"
else
  echo "librespot : RELANCÉ pendant l'essai (pid $pid0 -> $pid1) : KO"
fi
echo "-- journal de raspotify depuis $debut (erreurs, alertes)"
journalctl -u raspotify --since "$debut" --no-pager | grep -iE 'error|warn|busy|underrun|xrun' | tail -20
echo "-- sortie de mpg123"
tail -5 "$LOG"
systemctl is-active raspotify
vcgencmd get_throttled
echo
echo "Retour arrière : sudo reboot"
echo "  (ou : sudo cp /run/asound.conf.avant /etc/asound.conf && sudo systemctl restart raspotify)"
