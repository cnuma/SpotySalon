#!/usr/bin/env bash
# -----------------------------------------------------------------------------
# Projet     : SpotySalon
# Fichier    : tools/deploy-install.sh (copié par tools/deploy.ps1 dans un
#              dossier temporaire du Pi, jamais installé)
# Version    : v1.0  (2026-12-17)
# Signature  : #cNumaProd
# Journal    : v1.0 installation des fichiers du manifeste avec sauvegarde,
#                   /etc/cnuma-release, contrôle sha256 (T04, G5, P1)
# Usage      : sudo bash install.sh install   # installe puis contrôle
#              bash install.sh verify         # contrôle seulement
# Manifeste  : manifest.txt, une ligne par fichier : <mode> <chemin> <sha256>
#              (chemin relatif à /, fichier source dans files/<chemin>)
# -----------------------------------------------------------------------------
# Ne touche jamais à raspotify.service (P2) : seul lcd-watcher est redémarré.
# Le splash n'est pas lancé : l'écran appartient au watcher (G2, P4).

set -u
DIR="$(cd "$(dirname "$0")" && pwd)"
ACTION="${1:-verify}"
ROOT="${ROOT:-}"                   # simulation sur le PC : racine factice
SYSTEMCTL="${SYSTEMCTL:-systemctl}"  # simulation : SYSTEMCTL=echo
STAMP="$(date +%Y%m%d-%H%M%S)"
BACKUP="$ROOT/var/backups/spotysalon/$STAMP"

case "$ACTION" in
  install|verify) ;;
  *) echo "action inconnue : $ACTION (install ou verify)"; exit 2 ;;
esac
if [ "$ACTION" = install ] && [ -z "$ROOT" ] && [ "$(id -u)" != 0 ]; then
  echo "install doit être lancé avec sudo"; exit 2
fi
[ -f "$DIR/manifest.txt" ] || { echo "manifest.txt absent"; exit 2; }

ko=0; units_changed=0; restart_watcher=0; units=""
while read -r mode rel sum; do
  [ -n "${rel:-}" ] || continue
  dst="$ROOT/$rel"; src="$DIR/files/$rel"
  case "$rel" in etc/systemd/system/*.service) units="$units $dst" ;; esac
  if [ "$ACTION" = install ]; then
    if [ -f "$dst" ] && cmp -s "$src" "$dst"; then
      echo "inchangé  /$rel"
    else
      if [ -f "$dst" ]; then
        mkdir -p "$BACKUP/$(dirname "$rel")" && cp -p "$dst" "$BACKUP/$rel"
      fi
      mkdir -p "$(dirname "$dst")"
      if install -m "$mode" "$src" "$dst"; then echo "installé  /$rel"; else echo "ÉCHEC     /$rel"; ko=1; fi
      case "$rel" in etc/systemd/system/*) units_changed=1 ;; esac
      case "$rel" in usr/local/bin/lcd-watcher.py|etc/systemd/system/lcd-watcher.service) restart_watcher=1 ;; esac
    fi
  fi
  got="$(sha256sum "$dst" 2>/dev/null | cut -d' ' -f1)"
  if [ "$got" = "$sum" ]; then echo "  OK sha256 /$rel"; else echo "  KO sha256 /$rel"; ko=1; fi
done < "$DIR/manifest.txt"

if [ "$ACTION" = install ]; then
  [ -d "$BACKUP" ] && echo "sauvegardes : $BACKUP"
  if [ "$units_changed" = 1 ]; then $SYSTEMCTL daemon-reload; fi
  if [ -z "$ROOT" ]; then
    for u in $units; do systemd-analyze verify "$u" || ko=1; done
  fi
  if [ "$restart_watcher" = 1 ]; then
    $SYSTEMCTL restart lcd-watcher && echo "lcd-watcher redémarré"
  fi
  # La version n'est écrite que si tous les fichiers sont conformes (G5)
  if [ "$ko" = 0 ]; then
    install -m 644 "$DIR/cnuma-release" "$ROOT/etc/cnuma-release" && echo "écrit     /etc/cnuma-release"
  else
    echo "/etc/cnuma-release NON mis à jour : contrôle KO"
  fi
fi

echo "--- /etc/cnuma-release"
cat "$ROOT/etc/cnuma-release" 2>/dev/null || echo "(absent)"
if [ "$ko" = 0 ]; then echo "RÉSULTAT : OK"; else echo "RÉSULTAT : KO"; fi
exit "$ko"
