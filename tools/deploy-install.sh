#!/usr/bin/env bash
# -----------------------------------------------------------------------------
# Projet     : SpotySalon
# Fichier    : tools/deploy-install.sh (copié par tools/deploy.ps1 dans un
#              dossier temporaire du Pi, jamais installé)
# Version    : v1.5  (2026-12-20)
# Signature  : #cNumaProd
# Journal    : v1.0 installation des fichiers du manifeste avec sauvegarde,
#                   /etc/cnuma-release, contrôle sha256 (T04, G5, P1) ;
#              v1.1 refuse d'installer si la protection lecture seule est
#                   active : / en overlay, fichiers perdus au redémarrage
#                   (T15, D-09) ;
#              v1.2 unité modifiée : réactivée selon sa section [Install]
#                   (systemctl reenable) ; facade redémarré si facade.py ou
#                   son unité a changé (T16, D-10) ;
#              v1.3 unités .path ; réactivation seulement des unités qui ont
#                   une section [Install] ; reglages-web et
#                   reglages-sauver.path (re)démarrés s'ils ont changé (T18)
#              v1.4 unités .timer ; raspotify-garde.timer (re)démarré s'il a
#                   changé ; complément raspotify.service.d/ contrôlé avec
#                   l'unité du paquet, sans relancer raspotify : il prend
#                   effet au prochain démarrage (T33, D-24)
#              v1.5 radio redémarré si radio.py ou son unité a changé (T20)
# Usage      : sudo bash install.sh install   # installe puis contrôle
#              bash install.sh verify         # contrôle seulement
# Manifeste  : manifest.txt, une ligne par fichier : <mode> <chemin> <sha256>
#              (chemin relatif à /, fichier source dans files/<chemin>)
# -----------------------------------------------------------------------------
# Ne redémarre jamais raspotify.service (P2) : seuls lcd-watcher, facade,
# reglages-web, reglages-sauver.path, raspotify-garde.timer et radio sont
# redémarrés. Le complément de raspotify.service s'applique au prochain
# démarrage du Pi.
# Le splash n'est pas lancé : l'écran appartient au watcher (G2, P4).

set -u
DIR="$(cd "$(dirname "$0")" && pwd)"
ACTION="${1:-verify}"
ROOT="${ROOT:-}"                   # simulation sur le PC : racine factice
SYSTEMCTL="${SYSTEMCTL:-systemctl}"  # simulation : SYSTEMCTL=echo
# simulation : FSTYPE_RACINE=overlay pour tester le refus
FSTYPE_RACINE="${FSTYPE_RACINE:-$(findmnt -n -o FSTYPE / 2>/dev/null)}"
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

# Protection lecture seule (D-09) : en overlay, une installation irait en RAM
# et serait perdue au redémarrage, en laissant le dépôt croire le Pi à jour.
if [ "$FSTYPE_RACINE" = overlay ]; then
  echo "protection lecture seule : ACTIVE (/ en overlay)"
  if [ "$ACTION" = install ]; then
    echo "INSTALLATION REFUSÉE : désactiver la protection, redémarrer, puis relancer"
    echo "(docs/codex/05_BUILD_AND_TEST.md, mise à jour avec la protection)"
    echo "RÉSULTAT : KO"; exit 3
  fi
else
  echo "protection lecture seule : inactive"
fi

ko=0; units_changed=0; restart_watcher=0; restart_facade=0; restart_web=0; restart_path=0; restart_garde=0; restart_radio=0; verif_raspotify=0; units=""; reenable=""
while read -r mode rel sum; do
  [ -n "${rel:-}" ] || continue
  dst="$ROOT/$rel"; src="$DIR/files/$rel"
  case "$rel" in etc/systemd/system/*.service|etc/systemd/system/*.path|etc/systemd/system/*.timer) units="$units $dst" ;; esac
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
      case "$rel" in etc/systemd/system/*.service|etc/systemd/system/*.path|etc/systemd/system/*.timer)
        grep -q '^\[Install\]' "$src" && reenable="$reenable $(basename "$rel")" ;; esac
      case "$rel" in usr/local/bin/facade.py|etc/systemd/system/facade.service) restart_facade=1 ;; esac
      case "$rel" in usr/local/bin/lcd-watcher.py|etc/systemd/system/lcd-watcher.service) restart_watcher=1 ;; esac
      case "$rel" in usr/local/bin/reglages.py|etc/systemd/system/reglages-web.service) restart_web=1 ;; esac
      case "$rel" in etc/systemd/system/reglages-sauver.path) restart_path=1 ;; esac
      case "$rel" in etc/systemd/system/raspotify-garde.timer) restart_garde=1 ;; esac
      case "$rel" in etc/systemd/system/raspotify.service.d/*) verif_raspotify=1 ;; esac
      case "$rel" in usr/local/bin/radio.py|etc/systemd/system/radio.service) restart_radio=1 ;; esac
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
    if [ "$verif_raspotify" = 1 ]; then
      systemd-analyze verify raspotify.service || ko=1
      echo "complément de raspotify.service : actif au prochain démarrage du Pi"
    fi
  fi
  for u in $reenable; do
    $SYSTEMCTL reenable "$u" && echo "activé    $u" || ko=1
  done
  if [ "$restart_facade" = 1 ]; then
    $SYSTEMCTL restart facade && echo "facade redémarré"
  fi
  if [ "$restart_watcher" = 1 ]; then
    $SYSTEMCTL restart lcd-watcher && echo "lcd-watcher redémarré"
  fi
  if [ "$restart_web" = 1 ]; then
    $SYSTEMCTL restart reglages-web && echo "reglages-web redémarré" || ko=1
  fi
  if [ "$restart_path" = 1 ]; then
    $SYSTEMCTL restart reglages-sauver.path && echo "reglages-sauver.path redémarré" || ko=1
  fi
  if [ "$restart_radio" = 1 ]; then
    $SYSTEMCTL restart radio && echo "radio redémarré" || ko=1
  fi
  if [ "$restart_garde" = 1 ]; then
    $SYSTEMCTL restart raspotify-garde.timer && echo "raspotify-garde.timer redémarré" || ko=1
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
