#!/usr/bin/env bash
# -----------------------------------------------------------------------------
# Project   : Spotify LCD Hook for Librespot (Raspberry Pi)
# File      : /usr/local/bin/spotify-event.sh
# Version   : v1.3  (2025-09-09)
# Signature : #cNumaProd
# Changelog : v1.0 init; v1.1 meta.env stable; v1.2 volume & seek update;
#             v1.3 polish logging + keep last good fields when partial events
# -----------------------------------------------------------------------------

set -u
EVENT="${1:-${PLAYER_EVENT:-}}"

STATE_DIR="/run/librespot"
LOG_FILE="$STATE_DIR/nowplaying.txt"
CACHE_FILE="$STATE_DIR/lcd_cache.txt"
RAW_FILE="$STATE_DIR/lcd_raw.txt"
META_FILE="$STATE_DIR/meta.env"
mkdir -p "$STATE_DIR"

# --- Log compact (debug) -----------------------------------------------------
{
  echo "ts=$(date -Is)"
  echo "event=$EVENT"
  env | grep -E '^(NAME|ARTISTS|ALBUM|DURATION_MS|POSITION_MS|PLAYER_EVENT|TRACK_ID|URI|VOLUME)=' || true
  echo "-----"
} >> "$LOG_FILE"

# --- Helpers -----------------------------------------------------------------
fit() {
  local s="$1" n=16
  s="${s//$'\n'/ }"
  s="$(echo -n "$s" | sed 's/[[:space:]]\{1,\}/ /g; s/^ *//; s/ *$//')"
  if [ ${#s} -gt $n ]; then
    local cutlen=$((n-3))
    printf "%-${n}s" "$(echo -n "$s" | cut -c1-$cutlen)..."
  else
    printf "%-${n}s" "$s"
  fi
}
get_meta(){ [ -f "$META_FILE" ] && grep -m1 -E "^$1=" "$META_FILE" | cut -d= -f2- || echo ""; }

# --- Inputs from librespot ---------------------------------------------------
TITLE="${NAME:-}"
ARTIST="${ARTISTS:-}"
ALBUM="${ALBUM:-}"
DUR_MS="${DURATION_MS:-}"
POS_MS="${POSITION_MS:-}"
VOL_RAW="${VOLUME:-}"

# Deduce STATE from event
case "${EVENT:-}" in
  track_changed|playing) STATE="playing" ;;
  paused)                STATE="paused"  ;;
  stopped)               STATE="stopped" ;;
  *)                     STATE="$(get_meta STATE)"; [ -z "$STATE" ] && STATE="unknown" ;;
esac

# --- 1) Update display text only on real content changes ---------------------
case "${EVENT:-}" in
  track_changed|playing)
    if [ -n "$TITLE$ARTIST$ALBUM" ]; then
      RAW1="$TITLE"
      RAW2="${ARTIST:-$ALBUM}"
      echo "$(fit "$RAW1")|$(fit "$RAW2")" > "$CACHE_FILE"
      printf "%s\n%s\n" "${RAW1:-}" "${RAW2:-}" > "$RAW_FILE"
    fi
  ;;
esac

# --- 2) meta.env: always refresh position/volume/state -----------------------
# keep previous values if new event is partial
OLD_TITLE="$(get_meta TITLE)"
OLD_ARTIST="$(get_meta ARTIST)"
OLD_ALBUM="$(get_meta ALBUM)"
OLD_DUR="$(get_meta DURATION_MS)"
OLD_POS="$(get_meta POSITION_MS)"
OLD_VOL="$(get_meta VOLUME)"

NEW_TITLE="${TITLE:-$OLD_TITLE}"
NEW_ARTIST="${ARTIST:-$OLD_ARTIST}"
NEW_ALBUM="${ALBUM:-$OLD_ALBUM}"
NEW_DUR="${DUR_MS:-$OLD_DUR}"
NEW_POS="${POS_MS:-$OLD_POS}"
NEW_VOL="${VOL_RAW:-$OLD_VOL}"

{
  echo "TITLE=$(echo -n "$NEW_TITLE"  | tr '\n' ' ')"
  echo "ARTIST=$(echo -n "$NEW_ARTIST" | tr '\n' ' ')"
  echo "ALBUM=$(echo -n "$NEW_ALBUM"  | tr '\n' ' ')"
  echo "DURATION_MS=${NEW_DUR:-0}"
  echo "POSITION_MS=${NEW_POS:-0}"
  echo "STATE=${STATE}"
  echo "UPDATED_TS=$(date +%s)"
  echo "VOLUME=${NEW_VOL:-0}"
} > "$META_FILE"

exit 0
