#!/usr/bin/env bash
# -----------------------------------------------------------------------------
# Project   : SpotySalon - qui écrit sur la carte SD ? (T15, D-09)
# File      : audit-ecritures-sd.sh   (outil ponctuel, rien n'est installé)
# Version   : v1.2
# Signature : #cNumaProd
# Usage     : copier dans /tmp (en RAM), puis
#             sudo bash /tmp/audit-ecritures-sd.sh [durée_min]   (défaut 15)
#   Lancer pendant que la musique joue. Ctrl+C arrête plus tôt et affiche
#   quand même le bilan.
# Sécurité  : lecture seule ; n'écrit que dans /tmp (RAM), jamais sur la
#   carte SD. Ne touche à aucun service.
# Changelog : v1.0 inventaire, mesure du compteur d'écriture de mmcblk0 avec
#             compte à rebours, écrivains par processus, fichiers modifiés ;
#             v1.1 montages listés un par un (findmnt ne prend qu'un point),
#             ligne effacée avant chaque point, Storage=volatile reconnu,
#             dossiers modifiés listés aussi ; v1.2 si / est en overlay,
#             les fichiers modifiés sont signalés en RAM (surcouche).
# -----------------------------------------------------------------------------
set -u
DUR_MIN="${1:-15}"
DISK="mmcblk0"
STAT="/sys/block/$DISK/stat"
STEP=5                                  # secondes entre deux affichages

[ "$EUID" -eq 0 ] || { echo "Lancer avec sudo"; exit 1; }
[ -r "$STAT" ] || { echo "$STAT introuvable"; exit 1; }
[[ "$DUR_MIN" =~ ^[0-9]+$ ]] && [ "$DUR_MIN" -gt 0 ] || { echo "Durée en minutes entière"; exit 1; }

REF="$(mktemp /tmp/audit-sd.XXXXXX)"   # repère de date, en RAM
trap 'rm -f "$REF"' EXIT

titre() { printf '\n== %s\n' "$1"; }

# --- 1) Inventaire -----------------------------------------------------------
titre "Protection lecture seule (raspi-config : 0 = active, 1 = inactive)"
if command -v raspi-config >/dev/null; then
  raspi-config nonint get_overlay_now 2>/dev/null || echo "inconnu"
else
  echo "raspi-config absent"
fi
titre "Montages"
for m in / /boot/firmware /tmp; do
  findmnt -n -o TARGET,SOURCE,FSTYPE,OPTIONS "$m" 2>/dev/null || echo "$m : pas de montage à part"
done
titre "Échange (swap)"
cat /proc/swaps
printf 'dphys-swapfile : %s\n' "$(systemctl is-active dphys-swapfile 2>/dev/null)"
titre "Journal"
STORAGE="$(grep -hs '^Storage=' /etc/systemd/journald.conf /etc/systemd/journald.conf.d/*.conf | tail -n 1)"
echo "${STORAGE:-Storage non réglé (auto)}"
case "$STORAGE" in
  Storage=volatile|Storage=none) echo "journal en RAM (ou absent)" ;;
  Storage=persistent) echo "journal sur la carte" ;;
  *) if [ -d /var/log/journal ]; then echo "auto + /var/log/journal présent : journal sur la carte"
     else echo "auto sans /var/log/journal : journal en RAM"; fi ;;
esac
titre "Services et minuteries qui écrivent souvent"
for u in rsyslog fake-hwclock systemd-timesyncd logrotate.timer apt-daily.timer \
         apt-daily-upgrade.timer man-db.timer e2scrub_all.timer fstrim.timer; do
  printf '%-26s %s\n' "$u" "$(systemctl is-active "$u" 2>/dev/null)"
done

# --- 2) Mesure ----------------------------------------------------------------
lire() { awk '{print $5, $7}' "$STAT"; }            # écritures, secteurs écrits
declare -A IO0 COMM
for p in /proc/[0-9]*; do
  pid="${p#/proc/}"
  wb="$(awk '/^write_bytes/{print $2}' "$p/io" 2>/dev/null)" || continue
  [ -n "$wb" ] || continue
  IO0[$pid]="$wb"
  COMM[$pid]="$(cat "$p/comm" 2>/dev/null)"
done
read -r W0 S0 < <(lire)
touch "$REF"

TOTAL=$((DUR_MIN * 60))
DEBUT=$(date +%s)
ARRET=0
trap 'ARRET=1' INT

titre "Mesure pendant $DUR_MIN min : il est NORMAL d'attendre (Ctrl+C pour arrêter plus tôt)"
echo "Un point intermédiaire s'affiche chaque minute ; la barre avance toutes les $STEP s."
PALIER=60                               # secondes entre deux points intermédiaires
PROCHAIN=$PALIER
S_PREC=$S0
while :; do
  ECOULE=$(( $(date +%s) - DEBUT ))
  [ "$ECOULE" -gt "$TOTAL" ] && ECOULE=$TOTAL
  read -r W S < <(lire)
  KO=$(( (S - S0) / 2 ))
  N=$(( W - W0 ))
  if [ "$ECOULE" -ge "$PROCHAIN" ]; then
    printf '\r\033[K'
    printf 'point %02d:%02d  +%5d Ko depuis le point précédent | total %6d Ko en %4d écritures\n' \
      $((PROCHAIN / 60)) $((PROCHAIN % 60)) $(( (S - S_PREC) / 2 )) "$KO" "$N"
    S_PREC=$S
    PROCHAIN=$(( PROCHAIN + PALIER ))
  fi
  PLEIN=$(( ECOULE * 30 / TOTAL ))
  BARRE="$(printf '%*s' "$PLEIN" '' | tr ' ' '#')$(printf '%*s' $((30 - PLEIN)) '' | tr ' ' '.')"
  RESTE=$(( TOTAL - ECOULE ))
  printf '\r[%s] %02d:%02d écoulé, reste %02d:%02d | écrit sur la carte : %6d Ko en %4d écritures ' \
    "$BARRE" $((ECOULE / 60)) $((ECOULE % 60)) $((RESTE / 60)) $((RESTE % 60)) "$KO" "$N"
  [ "$ECOULE" -ge "$TOTAL" ] || [ "$ARRET" -eq 1 ] && break
  sleep "$STEP" || true
  [ "$ARRET" -eq 1 ] && break
done
trap - INT
echo
FIN=$(( $(date +%s) - DEBUT ))
[ "$ARRET" -eq 1 ] && echo "(arrêté avant la fin, bilan sur $((FIN / 60)) min $((FIN % 60)) s)"

# --- 3) Bilan -----------------------------------------------------------------
read -r W1 S1 < <(lire)
KO=$(( (S1 - S0) / 2 ))
titre "Bilan : écrit sur la carte SD"
printf '%d Ko en %d écritures en %d min %d s' "$KO" $((W1 - W0)) $((FIN / 60)) $((FIN % 60))
[ "$FIN" -gt 0 ] && printf ', soit environ %d Ko par heure' $(( KO * 3600 / FIN ))
echo

titre "Processus qui ont écrit sur un disque pendant la mesure (Ko)"
{
  for p in /proc/[0-9]*; do
    pid="${p#/proc/}"
    [ -n "${IO0[$pid]:-}" ] || continue
    wb="$(awk '/^write_bytes/{print $2}' "$p/io" 2>/dev/null)" || continue
    [ -n "$wb" ] || continue
    d=$(( (wb - IO0[$pid]) / 1024 ))
    [ "$d" -gt 0 ] && printf '%8d  %s (pid %s)\n' "$d" "${COMM[$pid]}" "$pid"
  done
} | sort -rn | head -15
echo "(les processus terminés pendant la mesure n'apparaissent pas)"

if [ "$(findmnt -n -o FSTYPE / 2>/dev/null)" = overlay ]; then
  titre "Fichiers (f) et dossiers (d) modifiés pendant la mesure : / en overlay, donc en RAM, pas sur la carte"
else
  titre "Fichiers (f) et dossiers (d) de la carte SD modifiés pendant la mesure"
fi
find / /boot/firmware -xdev \( -type f -o -type d \) -newer "$REF" -printf '%y %p\n' 2>/dev/null | head -60
echo
echo "Fin. Rien n'a été modifié sur le Pi."
