#!/usr/bin/env bash
# -----------------------------------------------------------------------------
# Projet    : SpotySalon
# Fichier   : tools/test_raspotify_garde.sh (lancé sur le PC, jamais installé)
# Version   : v1.1  (2026-12-19)
# Signature : #cNumaProd
# Journal   : v1.0 simulation de raspotify-garde.sh avec faux systemctl et
#             faux journalctl (T33, D-24, test G1)
#             v1.1 cas « Spirc shut down unexpectedly » (T36, D-26) : faux
#             date, MainPID et journal du processus en cours
# Usage     : bash tools/test_raspotify_garde.sh . <dossier temporaire vide>
# -----------------------------------------------------------------------------
set -u
RACINE="$1"; T="$2"
mkdir -p "$T/etat"
GARDE="$RACINE/rootfs/usr/local/bin/raspotify-garde.sh"
ok=1
MAINTENANT=2000000000    # faux « date +%s »

# Faux outils : état lu dans des fichiers du dossier temporaire
cat > "$T/systemctl" <<'F'
#!/usr/bin/env bash
case "$1" in
  is-active) cat "$T/actif" ;;
  show) case "$*" in *MainPID*) cat "$T/pid" ;; *) cat "$T/debut_us" ;; esac ;;
  restart) echo "$2" >> "$T/relances" ;;
esac
F
cat > "$T/journalctl" <<'F'
#!/usr/bin/env bash
case "$*" in
  *_PID=*)
    # journal du processus en cours : « Spirc » si demandé, pour ce PID seulement
    pid_demande="${1#_PID=}"
    echo "1999999000.123456 Raspotify librespot[$pid_demande]: [...] WARN  librespot_playback::player] Invalid start position"
    if [ -s "$T/spirc" ] && [ "$pid_demande" = "$(cat "$T/spirc_pid")" ]; then
      echo "$(cat "$T/spirc").000001 Raspotify librespot[$pid_demande]: [...] WARN  librespot] Spirc shut down unexpectedly"
    fi
    ;;
  *"3 min ago"*) n=$(cat "$T/n3") ;;&
  *"1 min ago"*) n=$(cat "$T/n1") ;;&
  *ago*)
    for _ in $(seq 1 "$n"); do echo "[...] WARN  librespot_core::dealer] Websocket connection failed: IO error"; done
    echo "[...] WARN  librespot_connect::state::context] couldn't load context info"
    ;;
esac
F
cat > "$T/date" <<F
#!/usr/bin/env bash
echo $MAINTENANT
F
chmod +x "$T/systemctl" "$T/journalctl" "$T/date"
export T SYSTEMCTL="$T/systemctl" JOURNALCTL="$T/journalctl" DATE="$T/date" \
  ETAT_DIR="$T/etat" UPTIME_FILE="$T/uptime"

# Par défaut : librespot 629, pas de Spirc arrêté
echo 629 > "$T/pid"; : > "$T/spirc"; echo 629 > "$T/spirc_pid"

cas() {  # nom actif uptime_s debut_s n3 n1 relances_attendues
  echo "$2" > "$T/actif"; echo "$3.42 100.0" > "$T/uptime"
  echo "$(( $4 * 1000000 ))" > "$T/debut_us"; echo "$5" > "$T/n3"; echo "$6" > "$T/n1"
  rm -f "$T/relances"
  sortie="$(bash "$GARDE")"
  n=0; [ -f "$T/relances" ] && n=$(wc -l < "$T/relances")
  if [ "$n" = "$7" ]; then echo "OK $1"; else echo "KO $1 (relances : $n, attendu $7) $sortie"; ok=0; fi
}

# Signe A (v1.0)
cas "service arrêté : rien"                          inactive 1000 100 30 10 0
cas "démarrage en cours : rien"                      activating 1000 100 30 10 0
cas "service récent (4 min) : rien"                  active 1000 760 30 10 0
cas "fonctionnement normal : rien"                   active 1000 100 0 0 0
cas "coupure courte rétablie : rien"                 active 1000 100 25 0 0
cas "début de panne (moins de 2 min) : rien"         active 1000 100 12 10 0
cas "liaison perdue depuis 3 min : relance"          active 1000 100 30 10 1
cas "2e relance dans l'heure"                        active 1400 100 30 10 1
cas "3e relance dans l'heure"                        active 1800 100 30 10 1
cas "4e dans l'heure : refusée"                      active 2000 100 30 10 0
cas "plus d'une heure après la 1re : relance"        active 4700 100 30 10 1
rm -f "$T/etat/raspotify-garde"

# Signe B (v1.1), relevé du 19 déc. 2026 : Spirc arrêté, aucun échec websocket
echo $(( MAINTENANT - 30 )) > "$T/spirc"
cas "Spirc arrêté il y a 30 s : rien (délai de grâce)" active 10000 100 1 0 0
echo $(( MAINTENANT - 540 )) > "$T/spirc"
cas "Spirc arrêté il y a 9 min, sans échecs : relance" active 10000 100 1 0 1
cas "Spirc arrêté, service récent (2 min) : relance"  active 10000 9880 0 0 1
rm -f "$T/etat/raspotify-garde"
echo 712 > "$T/pid"
cas "Spirc d'un librespot précédent : rien"           active 10000 100 0 0 0
echo 712 > "$T/spirc_pid"
cas "Spirc du nouveau librespot : relance"            active 10000 100 0 0 1
cas "Spirc, 2e relance dans l'heure"                  active 10100 100 0 0 1
cas "Spirc, 3e relance dans l'heure"                  active 10150 100 0 0 1
cas "Spirc, 4e dans l'heure : refusée"                active 10200 100 0 0 0
echo 0 > "$T/pid"
cas "MainPID 0 (pas de processus) : rien"             active 20000 100 0 0 0
echo 629 > "$T/pid"; echo 629 > "$T/spirc_pid"; : > "$T/spirc"; rm -f "$T/etat/raspotify-garde"

echo "" > "$T/debut_us"
echo active > "$T/actif"; rm -f "$T/relances"; bash "$GARDE" >/dev/null
[ ! -f "$T/relances" ] && echo "OK horodatage illisible : rien" || { echo "KO horodatage illisible"; ok=0; }

[ "$ok" = 1 ] && echo "RESULTAT OK" || echo "RESULTAT KO"
[ "$ok" = 1 ]
