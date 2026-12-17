#!/usr/bin/env bash
# -----------------------------------------------------------------------------
# Project   : SpotySalon - retrouver les GPIO de l'encodeur rotatif
# File      : find-encoder-pins.sh   (outil ponctuel, rien n'est installé)
# Signature : #cNumaProd
# Usage     : sudo bash find-encoder-pins.sh [durée_s]   (défaut 30 s)
#   Pendant le test : tourner LENTEMENT le bouton dans un sens, puis dans
#   l'autre, puis appuyer 2-3 fois. Le script affiche chaque GPIO qui change.
# Sécurité  : lecture seule, sauf activation du pull-up interne sur les
#   broches déjà en entrée (inoffensif). I2C (GPIO2/3) et UART (14/15) exclus.
#   Tout est remis comme avant à la fin.
# -----------------------------------------------------------------------------
set -u
DUR="${1:-30}"
EXCLUDE=" 2 3 14 15 "
PINS=()
declare -A ORIG LAST

command -v pinctrl >/dev/null || { echo "pinctrl introuvable"; exit 1; }
[ "$EUID" -eq 0 ] || { echo "Lancer avec sudo"; exit 1; }

for n in $(seq 4 27); do
  [[ "$EXCLUDE" == *" $n "* ]] && continue
  line="$(pinctrl get "$n")"
  [[ "$line" =~ :\ +ip ]] || continue          # seulement les broches en entrée
  ORIG[$n]="$line"
  PINS+=("$n")
  [[ "$line" =~ \ pu\  ]] || pinctrl set "$n" pu   # pull-up si absent
done

restore() {
  for n in "${PINS[@]}"; do
    if   [[ "${ORIG[$n]}" =~ \ pd\  ]]; then pinctrl set "$n" pd
    elif [[ "${ORIG[$n]}" =~ \ pn\  ]]; then pinctrl set "$n" pn
    fi
  done
}
trap restore EXIT

level() { [[ "$(pinctrl lev "$1")" == 1* ]] && echo 1 || echo 0; }

echo "Broches surveillées : ${PINS[*]}"
echo "Etat au repos :"
for n in "${PINS[@]}"; do LAST[$n]="$(level "$n")"; printf "  GPIO%-2s=%s\n" "$n" "${LAST[$n]}"; done
echo
echo ">>> Tourne le bouton lentement (un sens, puis l'autre), puis appuie dessus. ${DUR}s..."
declare -A COUNT
end=$(( $(date +%s) + DUR ))
while [ "$(date +%s)" -lt "$end" ]; do
  for n in "${PINS[@]}"; do
    v="$(level "$n")"
    if [ "$v" != "${LAST[$n]}" ]; then
      printf "%s  GPIO%-2s %s -> %s\n" "$(date +%T)" "$n" "${LAST[$n]}" "$v"
      LAST[$n]="$v"; COUNT[$n]=$(( ${COUNT[$n]:-0} + 1 ))
    fi
  done
done
echo
echo "=== Résumé (nombre de changements par GPIO)"
for n in "${!COUNT[@]}"; do echo "  GPIO$n : ${COUNT[$n]}"; done | sort -t: -k2 -nr
[ "${#COUNT[@]}" -eq 0 ] && echo "  Aucun changement détecté."
