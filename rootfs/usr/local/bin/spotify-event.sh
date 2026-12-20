#!/usr/bin/env bash
# -----------------------------------------------------------------------------
# Project   : Spotify LCD Hook for Librespot (Raspberry Pi)
# File      : /usr/local/bin/spotify-event.sh
# Version   : v1.6  (2026-12-20)
# Signature : #cNumaProd
# Changelog : v1.0 init; v1.1 meta.env stable; v1.2 volume & seek update;
#             v1.3 polish logging + keep last good fields when partial events
#             v1.4 fix remaining time: position no longer jumps back on events
#                  without POSITION_MS (volume, preload...), reset to 0 on
#                  track change; track_changed keeps pause state; artists
#                  joined with ", "; atomic write + lock; debug log capped;
#                  umask 022 so the watcher (user cnuma) can read /run/librespot
#             v1.5 LIBRESPOT_PID in meta.env (idle screen when librespot is
#                  gone, D-08); a new librespot instance makes the old state
#                  stale (stopped); ppid logged for debugging
#             v1.6 COVER_URL in meta.env: album cover for the home page
#                  (T38, D-29), taken from librespot's COVERS on
#                  track_changed (640 px image when present), https only,
#                  kept on other events
# Called by  : librespot (raspotify) via LIBRESPOT_ONEVENT in /etc/raspotify/conf
# -----------------------------------------------------------------------------

set -u
EVENT="${1:-${PLAYER_EVENT:-}}"

STATE_DIR="/run/librespot"
LOG_FILE="$STATE_DIR/nowplaying.txt"
CACHE_FILE="$STATE_DIR/lcd_cache.txt"
RAW_FILE="$STATE_DIR/lcd_raw.txt"
META_FILE="$STATE_DIR/meta.env"
LOG_MAX_LINES=300
# raspotify runs librespot with a strict umask (077): the LCD watcher (user
# cnuma) could not read our files. Make dir + files world-readable.
umask 022
mkdir -p "$STATE_DIR"
chmod 755 "$STATE_DIR" 2>/dev/null || true

# librespot can fire several events at once: serialise them
exec 9>"$STATE_DIR/.lock"
flock -w 2 9 || true

# --- Log compact (debug), capped so /run (RAM) never fills -------------------
{
  echo "ts=$(date -Is)"
  echo "event=$EVENT"
  echo "ppid=$PPID comm=$(cat /proc/$PPID/comm 2>/dev/null)"
  env | grep -E '^(NAME|ARTISTS|ALBUM|DURATION_MS|POSITION_MS|PLAYER_EVENT|TRACK_ID|URI|VOLUME|COVERS)=' || true
  echo "-----"
} >> "$LOG_FILE"
if [ "$(wc -l < "$LOG_FILE")" -gt $((LOG_MAX_LINES * 2)) ]; then
  tail -n "$LOG_MAX_LINES" "$LOG_FILE" > "$LOG_FILE.tmp" && mv -f "$LOG_FILE.tmp" "$LOG_FILE"
fi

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
is_int(){ [[ "${1:-}" =~ ^[0-9]+$ ]]; }

# --- Inputs from librespot ---------------------------------------------------
TITLE="${NAME:-}"
ARTISTS_RAW="${ARTISTS:-}"
ARTIST="${ARTISTS_RAW//$'\n'/, }"          # several artists -> "A, B"
ALBUM="${ALBUM:-}"
DUR_MS="${DURATION_MS:-}"
POS_MS="${POSITION_MS:-}"
VOL_RAW="${VOLUME:-}"
NOW="$(date +%s)"

# --- Previous values ---------------------------------------------------------
OLD_TITLE="$(get_meta TITLE)"
OLD_ARTIST="$(get_meta ARTIST)"
OLD_ALBUM="$(get_meta ALBUM)"
OLD_DUR="$(get_meta DURATION_MS)"
OLD_POS="$(get_meta POSITION_MS)"
OLD_VOL="$(get_meta VOLUME)"
OLD_STATE="$(get_meta STATE)"
OLD_TS="$(get_meta UPDATED_TS)"
OLD_COVER="$(get_meta COVER_URL)"

# --- librespot instance (D-08) -----------------------------------------------
# librespot runs this hook directly, so $PPID is librespot. If not (shell in
# between), LS_PID stays empty and the watcher skips its liveness check.
LS_PID=""
[ "$(cat /proc/$PPID/comm 2>/dev/null)" = "librespot" ] && LS_PID="$PPID"
OLD_LS_PID="$(get_meta LIBRESPOT_PID)"
if [ -n "$LS_PID" ] && [ -n "$OLD_LS_PID" ] && [ "$LS_PID" != "$OLD_LS_PID" ]; then
  OLD_STATE="stopped"   # raspotify restarted: what we knew is stale
fi

# Deduce STATE from event
case "${EVENT:-}" in
  playing) STATE="playing" ;;
  paused)  STATE="paused"  ;;
  stopped) STATE="stopped" ;;
  track_changed)
    # a new track while paused stays paused; librespot sends playing/paused next
    STATE="$OLD_STATE"
    case "$STATE" in ""|unknown|stopped) STATE="playing" ;; esac
    ;;
  *)       STATE="${OLD_STATE:-unknown}" ;;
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

# --- 2) Position: never let it jump back -------------------------------------
if is_int "$POS_MS"; then
  NEW_POS="$POS_MS"                                   # event gives the truth
elif [ "${EVENT:-}" = "track_changed" ]; then
  NEW_POS=0                                           # new track starts at 0
elif [ "$OLD_STATE" = "playing" ] && is_int "$OLD_POS" && is_int "$OLD_TS"; then
  NEW_POS=$(( OLD_POS + (NOW - OLD_TS) * 1000 ))      # carry on the estimate
else
  NEW_POS="${OLD_POS:-0}"
fi

# --- 3) Other fields: new track replaces everything, else keep last good ----
if [ "${EVENT:-}" = "track_changed" ]; then
  NEW_TITLE="$TITLE"; NEW_ARTIST="$ARTIST"; NEW_ALBUM="$ALBUM"
  NEW_DUR="${DUR_MS:-0}"
else
  NEW_TITLE="${TITLE:-$OLD_TITLE}"
  NEW_ARTIST="${ARTIST:-$OLD_ARTIST}"
  NEW_ALBUM="${ALBUM:-$OLD_ALBUM}"
  NEW_DUR="${DUR_MS:-$OLD_DUR}"
fi
NEW_VOL="${VOL_RAW:-$OLD_VOL}"

# Cover (T38): COVERS is one URL per line (several sizes); prefer the 640 px
# one (Spotify image id ...b273...), else the first. Strict charset: the home
# page puts it in an <img src>.
if [ "${EVENT:-}" = "track_changed" ]; then
  NEW_COVER=""
  set -f
  for u in ${COVERS:-}; do
    [[ "$u" =~ ^https://[A-Za-z0-9._~/%-]+$ ]] || continue
    [ -z "$NEW_COVER" ] && NEW_COVER="$u"
    case "$u" in *b273*) NEW_COVER="$u" ;; esac
  done
  set +f
else
  NEW_COVER="$OLD_COVER"
fi

if is_int "$NEW_DUR" && [ "$NEW_DUR" -gt 0 ] && [ "$NEW_POS" -gt "$NEW_DUR" ]; then
  NEW_POS="$NEW_DUR"
fi

# --- 4) meta.env, written atomically (the watcher never reads half a file) ---
{
  echo "TITLE=$(echo -n "$NEW_TITLE"  | tr '\n' ' ')"
  echo "ARTIST=$(echo -n "$NEW_ARTIST" | tr '\n' ' ')"
  echo "ALBUM=$(echo -n "$NEW_ALBUM"  | tr '\n' ' ')"
  echo "DURATION_MS=${NEW_DUR:-0}"
  echo "POSITION_MS=${NEW_POS:-0}"
  echo "STATE=${STATE}"
  echo "UPDATED_TS=${NOW}"
  echo "VOLUME=${NEW_VOL:-0}"
  echo "LIBRESPOT_PID=${LS_PID}"
  echo "COVER_URL=${NEW_COVER}"
} > "$META_FILE.tmp" && chmod 644 "$META_FILE.tmp" && mv -f "$META_FILE.tmp" "$META_FILE"

exit 0
