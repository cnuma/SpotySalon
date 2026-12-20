#!/usr/bin/env bash
# -----------------------------------------------------------------------------
# Projet     : SpotySalon
# Fichier    : /usr/local/bin/raspotify-garde.sh
# Version    : v1.1  (2026-12-19)
# Signature  : #cNumaProd
# Journal    : v1.0 chien de garde de librespot (T33, D-24) : relance
#                   raspotify quand la liaison avec Spotify est perdue depuis
#                   plus de 2 min (« Websocket connection failed » en
#                   continu, relevé du 19 déc. 2026) ; 3 relances par heure
#                   au plus
#              v1.1 relance aussi après « Spirc shut down unexpectedly »
#                   écrit par le librespot en cours, il y a plus de 60 s
#                   (T36, D-26) : le 19 déc. 2026 à 17:24, la panne est
#                   restée muette, sans échecs websocket répétés, et la v1.0
#                   n'a rien vu
# Usage      : lancé chaque minute par raspotify-garde.timer (root)
# -----------------------------------------------------------------------------
# Ne fait rien si raspotify est arrêté ou en cours de démarrage (le paquet a
# déjà Restart=always). Deux signes de panne :
#   A. échecs websocket en continu (pas dans les 5 min après le démarrage) ;
#   B. « Spirc shut down unexpectedly » écrit par le processus librespot en
#      cours (filtre _PID : une panne d'avant une relance ne compte plus).
# Simulation sur le PC : SYSTEMCTL, JOURNALCTL, DATE, ETAT_DIR et UPTIME_FILE
# remplaçables (tools/test_raspotify_garde.sh).

set -u
SYSTEMCTL="${SYSTEMCTL:-systemctl}"
JOURNALCTL="${JOURNALCTL:-journalctl}"
DATE="${DATE:-date}"
ETAT_DIR="${ETAT_DIR:-/run/spotysalon}"
UPTIME_FILE="${UPTIME_FILE:-/proc/uptime}"
MOTIF='Websocket connection failed'
MOTIF_SPIRC='Spirc shut down unexpectedly'
SEUIL_3MIN=20        # librespot réessaie toutes les 6 s : environ 2 min d'échecs
SEUIL_1MIN=5         # et encore en échec dans la dernière minute
DELAI_MIN_S=300      # signe A : pas avant 5 min de fonctionnement
DELAI_SPIRC_S=60     # signe B : laisser 60 s à librespot pour se reprendre
MAX_PAR_HEURE=3
JOURNAL_RELANCES="$ETAT_DIR/raspotify-garde"

[ "$($SYSTEMCTL is-active raspotify 2>/dev/null)" = active ] || exit 0

# Âge du service, en secondes, sur l'horloge monotone (insensible aux sauts)
debut_us="$($SYSTEMCTL show raspotify -p ActiveEnterTimestampMonotonic --value 2>/dev/null)"
maintenant_s="$(cut -d. -f1 "$UPTIME_FILE")"
case "$debut_us" in ''|*[!0-9]*) exit 0 ;; esac
age_s=$(( maintenant_s - debut_us / 1000000 ))

raison=""

# Signe B : arrêt inattendu de Spirc dans le librespot en cours
pid="$($SYSTEMCTL show raspotify -p MainPID --value 2>/dev/null)"
case "$pid" in ''|0|*[!0-9]*) pid="" ;; esac
if [ -n "$pid" ]; then
  t_spirc="$($JOURNALCTL "_PID=$pid" -o short-unix --no-pager 2>/dev/null \
    | grep "$MOTIF_SPIRC" | tail -n 1 | cut -d. -f1)"
  case "$t_spirc" in
    ''|*[!0-9]*) ;;
    *)
      depuis_s=$(( $($DATE +%s) - t_spirc ))
      [ "$depuis_s" -ge "$DELAI_SPIRC_S" ] \
        && raison="Spirc arrêté il y a $depuis_s s (librespot $pid)"
      ;;
  esac
fi

# Signe A : échecs websocket en continu
if [ -z "$raison" ] && [ "$age_s" -ge "$DELAI_MIN_S" ]; then
  echecs() { $JOURNALCTL -u raspotify --since "$1" -o cat --no-pager 2>/dev/null | grep -c "$MOTIF"; }
  n3="$(echecs '3 min ago')"
  n1="$(echecs '1 min ago')"
  [ "$n3" -ge "$SEUIL_3MIN" ] && [ "$n1" -ge "$SEUIL_1MIN" ] \
    && raison="$n3 échecs en 3 min, $n1 dans la dernière minute"
fi

[ -n "$raison" ] || exit 0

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
  echo "liaison Spotify perdue ($raison), mais déjà $recentes relances en 1 h : pas de relance"
  exit 0
fi
echo "$maintenant_s" >> "$JOURNAL_RELANCES"
echo "liaison Spotify perdue ($raison) : relance de raspotify"
$SYSTEMCTL restart raspotify
