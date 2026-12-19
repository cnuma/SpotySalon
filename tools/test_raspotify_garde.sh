#!/usr/bin/env bash
# -----------------------------------------------------------------------------
# Projet    : SpotySalon
# Fichier   : tools/test_raspotify_garde.sh (lancé sur le PC, jamais installé)
# Version   : v1.0  (2026-12-19)
# Signature : #cNumaProd
# Journal   : v1.0 simulation de raspotify-garde.sh avec faux systemctl et
#             faux journalctl (T33, D-24, test G1)
# Usage     : bash tools/test_raspotify_garde.sh . <dossier temporaire vide>
# -----------------------------------------------------------------------------
set -u
RACINE="$1"; T="$2"
mkdir -p "$T/etat"
GARDE="$RACINE/rootfs/usr/local/bin/raspotify-garde.sh"
ok=1

# Faux outils : état lu dans des fichiers du dossier temporaire
cat > "$T/systemctl" <<'F'
#!/usr/bin/env bash
case "$1" in
  is-active) cat "$T/actif" ;;
  show) cat "$T/debut_us" ;;
  restart) echo "$2" >> "$T/relances" ;;
esac
F
cat > "$T/journalctl" <<'F'
#!/usr/bin/env bash
# --since "3 min ago" ou "1 min ago" : nombre d'échecs dans le fichier n3 ou n1
case "$*" in *"3 min ago"*) n=$(cat "$T/n3") ;; *) n=$(cat "$T/n1") ;; esac
for _ in $(seq 1 "$n"); do echo "[...] WARN  librespot_core::dealer] Websocket connection failed: IO error"; done
echo "[...] WARN  librespot_connect::state::context] couldn't load context info"
F
chmod +x "$T/systemctl" "$T/journalctl"
export T SYSTEMCTL="$T/systemctl" JOURNALCTL="$T/journalctl" ETAT_DIR="$T/etat" UPTIME_FILE="$T/uptime"

cas() {  # nom actif uptime_s debut_s n3 n1 relances_attendues
  echo "$2" > "$T/actif"; echo "$3.42 100.0" > "$T/uptime"
  echo "$(( $4 * 1000000 ))" > "$T/debut_us"; echo "$5" > "$T/n3"; echo "$6" > "$T/n1"
  rm -f "$T/relances"
  sortie="$(bash "$GARDE")"
  n=0; [ -f "$T/relances" ] && n=$(wc -l < "$T/relances")
  if [ "$n" = "$7" ]; then echo "OK $1"; else echo "KO $1 (relances : $n, attendu $7) $sortie"; ok=0; fi
}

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
echo "" > "$T/debut_us"
echo active > "$T/actif"; rm -f "$T/relances"; bash "$GARDE" >/dev/null
[ ! -f "$T/relances" ] && echo "OK horodatage illisible : rien" || { echo "KO horodatage illisible"; ok=0; }

[ "$ok" = 1 ] && echo "RESULTAT OK" || echo "RESULTAT KO"
[ "$ok" = 1 ]
