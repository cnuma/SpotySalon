#!/usr/bin/env python3
import os, time, hashlib, itertools, fcntl
from unidecode import unidecode
from RPLCD.i2c import CharLCD

# ===== Réglages =====
I2C_ADDR  = 0x27   # ⚠️ mets 0x3f si i2cdetect montre 0x3f
BUS       = 1
COLS      = 16
STEP_MS   = 320
IDLE_MS   = 900
SPACER    = "   "
STATE_DIR = "/run/librespot"
CACHE_FILE= f"{STATE_DIR}/lcd_cache.txt"   # "L1|L2" (padé 16 par le hook)
RAW_FILE  = f"{STATE_DIR}/lcd_raw.txt"     # "raw1\nraw2"
LOCK_FILE = f"{STATE_DIR}/lcd.lock"        # lock partagé avec le hook

def rf(path):
    try:
        with open(path,"r",encoding="utf-8",errors="ignore") as f:
            return f.read()
    except: return ""

def cache_split(s):
    return s.split("|",1) if "|" in s else (s,"")

def sig():
    raw, cache = rf(RAW_FILE), rf(CACHE_FILE)
    h = hashlib.sha1((raw+"\n--\n"+cache).encode("utf-8","ignore")).hexdigest()
    return h, raw, cache

def sanitize(s): return unidecode((s or "").replace("\n"," ").strip())

def make_cycle(text, width):
    t = sanitize(text)
    if len(t) <= width:
        while True: yield t.ljust(width)[:width]
    track = t + SPACER + t
    span = len(t) + len(SPACER)
    for i in itertools.cycle(range(span)):
        yield track[i:i+width]

def main():
    base, raw, cache = sig()
    raw1, raw2 = (raw.split("\n",1)+[""])[:2] if "\n" in raw else ("","")
    c1_pad, c2_pad = cache_split(cache)  # déjà padés à 16

    it1 = make_cycle(raw1 or c1_pad, COLS)
    it2 = make_cycle(raw2 or c2_pad, COLS)

    time.sleep(IDLE_MS/1000.0)
    if sig()[0] != base: return

    lcd = CharLCD(i2c_expander='PCF8574', address=I2C_ADDR, port=BUS,
                  cols=COLS, rows=2, charmap='A02', auto_linebreaks=False)

    # Première peinture: ré-écrit les 2 lignes depuis le cache (post init)
    c1p, c2p = cache_split(rf(CACHE_FILE))
    c1p = sanitize(c1p).ljust(COLS)[:COLS]
    c2p = sanitize(c2p).ljust(COLS)[:COLS]
    with open(LOCK_FILE,"w") as lf:
        fcntl.flock(lf, fcntl.LOCK_EX)
        lcd.cursor_pos=(0,0); lcd.write_string(c1p)
        lcd.cursor_pos=(1,0); lcd.write_string(c2p)

    while True:
        cur, _, _ = sig()
        if cur != base: break

        # Fenêtre scroll pour les deux lignes
        w1 = next(it1)[:COLS]
        w2 = next(it2)[:COLS]

        # MAIS: pour la ligne qui n'a pas besoin de scroll (<=16 en RAW),
        # on réutilise le contenu PADÉ du cache à chaque tick (immobile)
        raw_len1 = len(sanitize(raw1))
        raw_len2 = len(sanitize(raw2))
        if raw_len1 <= COLS:
            c1p, _ = cache_split(rf(CACHE_FILE))
            w1 = sanitize(c1p).ljust(COLS)[:COLS]
        if raw_len2 <= COLS:
            _, c2p = cache_split(rf(CACHE_FILE))
            w2 = sanitize(c2p).ljust(COLS)[:COLS]

        try:
            with open(LOCK_FILE,"w") as lf:
                fcntl.flock(lf, fcntl.LOCK_EX)
                lcd.cursor_pos=(0,0); lcd.write_string(w1)
                lcd.cursor_pos=(1,0); lcd.write_string(w2)
        except Exception:
            break

        time.sleep(STEP_MS/1000.0)

if __name__ == "__main__":
    try: main()
    except KeyboardInterrupt: pass
