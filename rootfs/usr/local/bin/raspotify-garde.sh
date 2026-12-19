#!/usr/bin/env bash
# -----------------------------------------------------------------------------
# Projet     : SpotySalon
# Fichier    : /usr/local/bin/raspotify-garde.sh
# Version    : v1.0  (2026-12-19)
# Signature  : #cNumaProd
# Journal    : v1.0 chien de garde de librespot (T33, D-24) : relance
#                   raspotify quand la liaison avec Spotify est perdue depuis
#                   plus de 2 min (« Websocket connection failed » en
#                   continu, relevé du 19 déc. 2026) ; 3 relances par heure
#                   au plus
# Usage      : lancé chaque minute par raspotify-garde.timer (root)
# -----------------------------------------------------------------------------
# Ne fait rien si raspotify est arrêté ou en cours de démarrage (le paquet a
# déjà Restart=always) ni dans les 5 min qui suivent son démarrage.
# Simulation sur le PC : SYSTEMCTL, JOURNALCTL, ETAT_DIR et UPTIME_FILE
# remplaçables (tools/test_raspotify_garde.sh).

set -u
SYSTEMCTL="${SYSTEMCTL:-systemctl}"
JOURNALCTL="${JOURNALCTL:-journalctl}"
ETAT_DIR="${ETAT_DIR:-/run/spotysalon}"
UPTIME_FILE="${UPTIME_FILE:-/proc/uptime}"
MOTIF='Websocket connection failed'
SEUIL_3MIN=20        # librespot réessaie toutes les 6 s : environ 2 min d'échecs
SEUIL_1MIN=5         # et encore en échec dans la dernière minute
DELAI_MIN_S=300      # pas avant 5 min de fonctionnement
MAX_PAR_HEURE=3
JOURNAL_RELANCES="$ETAT_DIR/raspotify-garde"

[ "$($SYSTEMCTL is-active raspotify 2>/dev/null)" = active ] || exit 0

# Âge du service, en secondes, sur l'horloge monotone (insensible aux sauts)
debut_us="$($SYSTEMCTL show raspotify -p ActiveEnterTimestampMonotonic --value 2>/dev/null)"
maintenant_s="$(cut -d. -f1 "$UPTIME_FILE")"
case "$debut_us" in ''|*[!0-9]*) exit 0 ;; esac
age_s=$(( maintenant_s - debut_us / 1000000 ))
[ "$age_s" -ge "$DELAI_MIN_S" ] || exit 0

echecs() { $JOURNALCTL -u raspotify --since "$1" -o cat --no-pager 2>/dev/null | grep -c "$MOTIF"; }
n3="$(echecs '3 min ago')"
n1="$(echecs '1 min ago')"
[ "$n3" -ge "$SEUIL_3MIN" ] && [ "$n1" -ge "$SEUIL_1MIN" ] || exit 0

# Limite de relances (fichier en RAM, une ligne par relance : secondes monotones)
mkdir -p "$ETAT_DIR"
recentes=0
if [ -f "$JOURNAL_RELANCES" ]; then
  while read -r t; do
    case "$t" in ''|*[!0-9]*) continue ;; esac
    [ $(( maintenant_s - t )) -lt 3600 ] && recentes=$(( recentes + 1 ))
  done < "$JOURNAL_RELANCES"
fi
if [ "$recentes" -ge "$MAX_PAR_HEURE" ]; then
  echo "liaison Spotify perdue ($n3 échecs en 3 min), mais déjà $recentes relances en 1 h : pas de relance"
  exit 0
fi
echo "$maintenant_s" >> "$JOURNAL_RELANCES"
echo "liaison Spotify perdue ($n3 échecs en 3 min, $n1 dans la dernière minute) : relance de raspotify"
$SYSTEMCTL restart raspotify
