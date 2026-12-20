#!/usr/bin/env python3
# -----------------------------------------------------------------------------
# Project   : Spotify LCD Watcher (Raspberry Pi, HD44780 I²C)
# File      : /usr/local/bin/lcd-watcher.py
# Version   : v1.8  (2026-12-20)
# Signature : #cNumaProd
# Changelog : v1.0 base (scroll title/artist)
#             v1.1 stable loop, no clear/flicker
#             v1.2 right-aligned remaining time + persistent volume
#             v1.3 2-col icons (play triangle 1-char + pause centred), fixed-width header
#             v1.4 idle screen (D-08): device name only when nothing plays
#                  (stopped, no state yet, librespot gone); backlight stays on
#             v1.5 standby (D-11, D-12): blank screen, backlight off while
#                  /run/spotysalon/etat says ETAT=veille (written by
#                  facade.py); splash (version + commit, from lcd-splash v1.1)
#                  for 3 s at the first wake after power-up; no state file:
#                  behaves as v1.4 (screen on)
#             v1.6 boot phases (T35, D-25): while facade.py writes
#                  ETAT=attente, line 1 "Demarrage" + time since power-up,
#                  line 2 the phase (network, clock, Spotify); then
#                  "Pret, en veille" for 2 s before the standby blank screen
#             v1.8 live radio (T20, D-17, D-20, D-28), read from
#                  /run/spotysalon-radio/etat (written by radio.py): line 1
#                  station name, line 2 stream title (ICY) scrolling, or
#                  "Connexion..." / "En direct"; the last source asked for
#                  wins (D-28): a running radio is shown even while Spotify
#                  plays (muted by radio.py); radio messages (refusal, no
#                  station...) shown 3 s over everything except standby
# -----------------------------------------------------------------------------

import os, re, time, hashlib
from unidecode import unidecode
from RPLCD.i2c import CharLCD

# --- Settings ----------------------------------------------------------------
STATE_DIR = "/run/librespot"
RAW_FILE  = f"{STATE_DIR}/lcd_raw.txt"
META_FILE = f"{STATE_DIR}/meta.env"
FACADE_DIR  = "/run/spotysalon"          # written by facade.py (D-10)
ETAT_FILE   = f"{FACADE_DIR}/etat"
SPLASH_FLAG = f"{FACADE_DIR}/splash_vu"   # RAM: shown once per power-up
SPLASH_S    = 3
RADIO_FILE  = "/run/spotysalon-radio/etat"   # written by radio.py (T20)
RADIO_STALE_S = 15                           # radio.py rewrites every 5 s
MESSAGE_S   = 3
READY_S     = 2                           # "Pret" shown before standby (D-25)
BOOT_TEXT   = {                           # PHASE written by facade.py v1.5
    "reseau":  "Attente reseau",
    "heure":   "Attente heure",
    "spotify": "Lance Spotify...",
}

COLS     = 16
LCD_ADDR = 0x27      # set to 0x3f if your backpack is 0x3F
LCD_BUS  = 1

STEP_MS  = 500       # refresh / scroll tick
IDLE_MS  = 900       # delay before starting scroll
SPACER   = "   "     # gap between scroll loops
IDLE_TEXT = "SpotiPi - Salon"   # Spotify Connect name (G10), idle screen line 1

# --- Utils -------------------------------------------------------------------
def rf(p):
    try:
        return open(p,"r",encoding="utf-8",errors="ignore").read()
    except:
        return ""

def sanitize(s): return unidecode((s or "").replace("\n"," ").strip())

def ms_to_mmss(ms):
    ms = max(0, int(ms))
    m, s = divmod(ms//1000, 60)
    return f"{m}:{s:02d}"

def parse_meta(s):
    d={}
    for line in s.splitlines():
        if "=" in line:
            k,v=line.split("=",1); d[k.strip()]=v.strip()
    for k,defv in [("TITLE",""),("ARTIST",""),("ALBUM",""),
                   ("DURATION_MS","0"),("POSITION_MS","0"),
                   ("STATE","unknown"),("UPDATED_TS","0"),("VOLUME","0")]:
        d.setdefault(k,defv)
    return d

def estimate_pos(meta):
    pos=int(meta.get("POSITION_MS","0") or 0)
    dur=int(meta.get("DURATION_MS","0") or 0)
    ts=int(meta.get("UPDATED_TS","0") or 0)
    if meta.get("STATE")=="playing" and dur>0 and ts>0:
        pos += max(0, int(time.time())-ts)*1000
    if dur>0: pos=min(pos,dur)
    return pos,dur

def volume_percent(vol_raw):
    try: v=int(vol_raw)
    except: return 0
    if v<=100:  return max(0,min(100,v))
    if v<=1024: return max(0,min(100, round(v*100/1024)))
    if v<=4096: return max(0,min(100, round(v*100/4096)))
    if v<=65535:return max(0,min(100, round(v*100/65535)))
    return max(0,min(100, round(v*100/65535)))

def facade_state(text=None):
    """'veille', 'marche', 'attente', or '' when facade.py has written nothing."""
    m = re.search(r"^ETAT=(\w+)", rf(ETAT_FILE) if text is None else text, re.M)
    return m.group(1) if m else ""

def read_radio():
    """radio.py state; {} if absent or stale (service stopped)."""
    d = parse_keys(rf(RADIO_FILE))
    try:
        if time.time() - int(d.get("UPDATED_TS", "0")) > RADIO_STALE_S:
            return {}
    except ValueError:
        return {}
    return d

def parse_keys(s):
    d={}
    for line in s.splitlines():
        if "=" in line:
            k,v=line.split("=",1); d[k.strip()]=v.strip()
    return d
def uptime_s():
    try:
        return float(rf("/proc/uptime").split()[0])
    except (IndexError, ValueError):
        return 0.0

def boot_lines(etat_text, up_s, ready=False):
    """Boot screen (D-25): 'Demarrage' + m:ss since power-up, then the phase."""
    elapsed = ms_to_mmss(up_s * 1000)
    line1 = "Demarrage".ljust(COLS - len(elapsed))[:COLS - len(elapsed)] + elapsed
    if ready:
        line2 = "Pret, en veille"
    else:
        m = re.search(r"^PHASE=(\w+)", etat_text, re.M)
        line2 = BOOT_TEXT.get(m.group(1) if m else "", "Attente...")
    return line1[:COLS], line2.ljust(COLS)[:COLS]

def read_release():
    data = {"VERSION":"v?.?", "BUILD_DATE":"(unknown)", "SHA":""}
    for line in rf("/etc/cnuma-release").splitlines():
        m=re.match(r'(VERSION|BUILD_DATE|SHA)=(.*)\s*$', line.strip())
        if m:
            data[m.group(1)] = m.group(2)
    return data

def splash_lines():
    # same text as lcd-splash.py v1.1 (moved here by D-12)
    meta = read_release()
    sha = meta['SHA']
    if sha:                                   # ex: v1.6.0 79a5557 (or 79a5557*)
        mark = "*" if sha.endswith("+modif") else ""
        line2 = f"{meta['VERSION']} {sha[:7]}{mark}"
    else:                                     # release written by hand (old)
        line2 = f"{meta['VERSION']}  {meta['BUILD_DATE'][0:5]}"
    return "#cNumaProd".ljust(COLS)[:COLS], line2.ljust(COLS)[:COLS]

def librespot_alive(pid):
    # no PID recorded (old hook, shell in between): cannot tell, assume alive
    if not pid.isdigit():
        return True
    return rf(f"/proc/{pid}/comm").strip() == "librespot"

def signature():
    raw, meta = rf(RAW_FILE), rf(META_FILE)
    return hashlib.sha1((raw+"\n--\n"+meta).encode("utf-8","ignore")).hexdigest(), raw, meta

def make_cycle(text, width):
    t = sanitize(text)
    if len(t) <= width:
        while True: yield t.ljust(width)[:width]
    track = t + SPACER + t
    span  = len(t) + len(SPACER)
    while True:
        for i in range(span):
            yield track[i:i+width]

# --- Main --------------------------------------------------------------------
def main():
    lcd = CharLCD(i2c_expander='PCF8574', address=LCD_ADDR, port=LCD_BUS,
                  cols=COLS, rows=2, charmap='A02', auto_linebreaks=False,
                  backlight_enabled=False)
    backlight = None                    # unknown until the first pass

    # Custom glyphs
    # ▶ Play : 1 char (triangle)
    char_play_left = (
        0b10000,
        0b11000,
        0b11100,
        0b11110,
        0b11100,
        0b11000,
        0b10000,
        0b00000,
    )
    # ⏸ Pause : 2 chars, bars centered (2 px each) + 1 px inner gap
    # left  -> cols 2-3 (0b00110)
    # right -> cols 3-4 (0b01100)
    char_pause_left  = tuple([0b00110]*8)
    char_pause_right = tuple([0b01100]*8)

    lcd.create_char(0, char_play_left)
    lcd.create_char(2, char_pause_left)
    lcd.create_char(3, char_pause_right)

    last_sig = None
    cur1 = cur2 = None
    it2 = None
    scroll_ready = 0
    radio_key = None                    # (station, title, state) on screen
    booting = False                     # boot phases shown (D-25)

    while True:
        try:
            etat_text = rf(ETAT_FILE)
            state_f = facade_state(etat_text)
            # Boot phases (D-25): screen on, phase on line 2
            if state_f == "attente":
                if backlight is not True:
                    lcd.backlight_enabled = True; backlight = True
                l1, l2 = boot_lines(etat_text, uptime_s())
                if l1 != cur1:
                    lcd.cursor_pos=(0,0); lcd.write_string(l1); cur1=l1
                if l2 != cur2:
                    lcd.cursor_pos=(1,0); lcd.write_string(l2); cur2=l2
                booting = True; last_sig = None; it2 = None
                time.sleep(STEP_MS/1000.0)
                continue
            # End of boot: "Pret" for a moment, then standby
            if booting:
                booting = False
                if backlight is True:
                    l1, l2 = boot_lines(etat_text, uptime_s(), ready=True)
                    lcd.cursor_pos=(0,0); lcd.write_string(l1)
                    lcd.cursor_pos=(1,0); lcd.write_string(l2)
                    time.sleep(READY_S)
                    cur1 = cur2 = None
            # Standby (D-11): blank screen, backlight off
            if state_f == "veille":
                if backlight is not False:
                    lcd.clear(); lcd.backlight_enabled = False; backlight = False
                    cur1 = cur2 = None; last_sig = None; it2 = None
                time.sleep(STEP_MS/1000.0)
                continue
            if backlight is not True:
                lcd.backlight_enabled = True; backlight = True
                # first wake after power-up: splash (D-12)
                if state_f == "marche" and not os.path.exists(SPLASH_FLAG):
                    l1, l2 = splash_lines()
                    lcd.cursor_pos=(0,0); lcd.write_string(l1)
                    lcd.cursor_pos=(1,0); lcd.write_string(l2)
                    try: open(SPLASH_FLAG, "w").close()
                    except OSError: pass
                    time.sleep(SPLASH_S)
                    cur1 = cur2 = None; last_sig = None; it2 = None

            s, raw, meta_s = signature()
            meta = parse_meta(meta_s)
            artist, title = meta.get("ARTIST",""), meta.get("TITLE","")
            state = meta.get("STATE","unknown")
            vol_pct = volume_percent(meta.get("VOLUME","0"))

            # Radio message (T20): refusal, no station... 3 s, over everything
            radio = read_radio()
            try: msg_age = time.time() - int(radio.get("MESSAGE_TS", "0") or 0)
            except ValueError: msg_age = MESSAGE_S
            if radio.get("MESSAGE1") and 0 <= msg_age < MESSAGE_S:
                line1 = sanitize(radio["MESSAGE1"])[:COLS].ljust(COLS)
                line2 = sanitize(radio.get("MESSAGE2", ""))[:COLS].ljust(COLS)
                if line1 != cur1:
                    lcd.cursor_pos=(0,0); lcd.write_string(line1); cur1=line1
                if line2 != cur2:
                    lcd.cursor_pos=(1,0); lcd.write_string(line2); cur2=line2
                last_sig = None; it2 = None; radio_key = None
                time.sleep(STEP_MS/1000.0)
                continue

            # Live radio (T20): it has the floor while it runs (D-28)
            if radio.get("ETAT") in ("connexion", "lecture"):
                if radio["ETAT"] == "connexion":
                    text2 = "Connexion..."
                else:
                    text2 = radio.get("TITRE") or "En direct"
                key = (radio.get("STATION", ""), text2)
                if key != radio_key or it2 is None or cur1 is None:
                    radio_key = key
                    line1 = sanitize(key[0])[:COLS].ljust(COLS)
                    if line1 != cur1:
                        lcd.cursor_pos=(0,0); lcd.write_string(line1); cur1=line1
                    it2 = make_cycle(text2, COLS)
                    scroll_ready = time.time() + (IDLE_MS/1000.0)
                    w2 = next(it2); lcd.cursor_pos=(1,0); lcd.write_string(w2); cur2=w2
                elif time.time() >= scroll_ready:
                    w2 = next(it2)
                    if w2 != cur2:
                        lcd.cursor_pos=(1,0); lcd.write_string(w2[:COLS]); cur2=w2
                last_sig = None                 # redraw track when Spotify is back
                time.sleep(STEP_MS/1000.0)
                continue
            if radio_key is not None:
                radio_key = None; it2 = None

            # Idle screen (D-08): nothing plays on this device
            if state not in ("playing", "paused") or \
               not librespot_alive(meta.get("LIBRESPOT_PID", "")):
                line1 = IDLE_TEXT[:COLS].ljust(COLS)
                line2 = " " * COLS
                if line1 != cur1:
                    lcd.cursor_pos=(0,0); lcd.write_string(line1); cur1=line1
                if line2 != cur2:
                    lcd.cursor_pos=(1,0); lcd.write_string(line2); cur2=line2
                last_sig = None; it2 = None     # redraw track on next play
                time.sleep(STEP_MS/1000.0)
                continue

            # Line 1: "Vol:xxx " + icon (2 cols) + timer packed to far right (no trailing space)
            pos, dur = estimate_pos(meta)
            rem = max(0, dur - pos)
            rem_txt = "-" + ms_to_mmss(rem) if dur > 0 else "--:--"

            left = f"Vol:{vol_pct:03d} "       # fixed width (8 cols)
            if state == "playing":
                icon = "\x00 "                  # play = 1 char + space (2 cols)
            elif state == "paused":
                icon = "\x02\x03"               # pause = 2 chars
            else:
                icon = "  "                     # unknown = 2 spaces

            base = (left + icon)
            maxlen = COLS - len(rem_txt)        # leave room for right-most timer
            base = base[:maxlen].ljust(maxlen)
            line1 = base + rem_txt
            if line1 != cur1:
                lcd.cursor_pos=(0,0); lcd.write_string(line1); cur1=line1

            # Line 2: "Artist - Title" scrolling
            if s != last_sig:
                last_sig = s
                text = f"{artist} - {title}".strip(" -")
                it2 = make_cycle(text, COLS)
                scroll_ready = time.time() + (IDLE_MS/1000.0)
                w2 = next(it2); lcd.cursor_pos=(1,0); lcd.write_string(w2); cur2=w2

            if it2:
                w2 = next(it2) if time.time() >= scroll_ready else cur2
                if w2 and w2 != cur2:
                    lcd.cursor_pos=(1,0); lcd.write_string(w2[:COLS]); cur2=w2

            time.sleep(STEP_MS/1000.0)
        except Exception:
            time.sleep(0.2)
            continue

if __name__ == "__main__":
    try: main()
    except KeyboardInterrupt: pass
