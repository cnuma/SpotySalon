#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
LCD 16x2 "Now Playing" daemon pour Raspberry Pi
- Lit /run/nowplaying.json (écrit par spotify-event.sh)
- Affiche artiste / titre, avec scroll doux et pictogramme ASCII d'état
- Zéro écriture disque (fichiers en /run = RAM)
"""

import json, time
from pathlib import Path
from unidecode import unidecode
from RPLCD.i2c import CharLCD

# ---------- Réglages ----------
NOWPLAY      = Path("/run/nowplaying.json")  # JSON produit par spotify-event.sh
POLL_MS      = 200                           # période d'animation/lecture (ms)
COLS, ROWS   = 16, 2                         # LCD 16x2
ICON_WIDTH   = 2                             # 2 colonnes pour l'icône ASCII ("> ", "||", "[]", "..")
WINDOW       = COLS - ICON_WIDTH             # fenêtre de texte utile après icône
IDLE_MSG     = ("Spotify", "En attente...")  # message d'accueil
IDLE_TIMEOUT = 120                           # (s) sans mise à jour avant retour idle

STATE_ICONS = { "Playing": "> ", "Paused": "||", "Stopped": "[]" }
DEFAULT_ICON = ".."

# Liste d'adresses I2C possibles (PCF8574/PCF8574A)
I2C_ADDRESSES = (0x27, 0x3F, 0x20, 0x21, 0x22, 0x23, 0x24, 0x25, 0x26)

# ---------- Helpers ----------
def open_lcd():
    last_err = None
    for addr in I2C_ADDRESSES:
        try:
            lcd = CharLCD('PCF8574', address=addr, port=1, cols=COLS, rows=ROWS,
                          charmap='A02', auto_linebreaks=False)
            try:
                lcd.backlight_enabled = True
            except Exception:
                pass
            return lcd
        except Exception as e:
            last_err = e
    raise RuntimeError(f"LCD I2C introuvable sur bus 1 (essayé: {', '.join(hex(a) for a in I2C_ADDRESSES)})\n{last_err}")

def sanitize(s: str) -> str:
    """ASCII doux + espaces compactés (évite glyphes exotiques sur HD44780)"""
    return " ".join(unidecode((s or "")).split())

def slice_or_pad(s: str, i: int) -> str:
    """Fenêtre glissante de largeur WINDOW, padding si court"""
    return (s.ljust(WINDOW) if len(s) <= WINDOW else s[i:i+WINDOW].ljust(WINDOW))

def load_nowplaying():
    """Retourne (artist, title, state, mtime) ou valeurs vides si absent/illisible."""
    if not NOWPLAY.exists():
        return "", "", "unknown", 0.0
    try:
        txt   = NOWPLAY.read_text(errors='ignore')
        obj   = json.loads(txt)
        mtime = NOWPLAY.stat().st_mtime
        return obj.get("artist",""), obj.get("title",""), obj.get("state",""), mtime
    except Exception:
        return "", "", "unknown", 0.0

# ---------- Boucle principale ----------
def main():
    lcd = open_lcd()
    lcd.clear()

    # État "collant" : on mémorise les dernières valeurs valides
    last_artist = ""
    last_title  = ""
    last_state  = "unknown"
    last_mtime  = 0.0

    # Fenêtres de scroll + dernier frame écrit (pour limiter les écritures)
    i1 = i2 = 0
    last_frame = ("","")

    # Affichage initial (idle)
    l1_full, l2_full = IDLE_MSG
    lcd.cursor_pos = (0, 0); lcd.write_string(l1_full.ljust(WINDOW))
    lcd.cursor_pos = (1, 0); lcd.write_string(l2_full.ljust(WINDOW))

    while True:
        # Lire JSON RAM
        a, t, state, mtime = load_nowplaying()
        a, t = sanitize(a), sanitize(t)

        # Mise à jour des valeurs collantes si le fichier a bougé
        if mtime and mtime != last_mtime:
            if a:     last_artist = a
            if t:     last_title  = t
            if state: last_state  = state
            last_mtime = mtime

        # Choix du contenu à afficher
        now = time.time()
        if last_state == "Stopped":
            l1_full, l2_full = IDLE_MSG
        elif (now - last_mtime) > IDLE_TIMEOUT:
            l1_full, l2_full = IDLE_MSG
        elif last_artist or last_title:
            l1_full = last_artist if last_artist else "Spotify"
            l2_full = last_title  if last_title  else ("Lecture" if last_state == "Playing" else "—")
        else:
            l1_full, l2_full = IDLE_MSG

        # Icône d’état ASCII
        icon = STATE_ICONS.get(last_state, DEFAULT_ICON)

        # Frames avec scroll indépendant sur chaque ligne
        frame = (
            icon + slice_or_pad(l1_full, i1),
            icon + slice_or_pad(l2_full, i2)
        )

        # Écriture LCD uniquement si le frame change (réduit scintillement)
        if frame != last_frame:
            lcd.cursor_pos = (0, 0); lcd.write_string(frame[0])
            lcd.cursor_pos = (1, 0); lcd.write_string(frame[1])
            last_frame = frame

        # Avancer le scroll
        i1 = (i1 + 1) % (max(1, len(l1_full) - WINDOW + 1)) if len(l1_full) > WINDOW else 0
        i2 = (i2 + 1) % (max(1, len(l2_full) - WINDOW + 1)) if len(l2_full) > WINDOW else 0

        time.sleep(POLL_MS / 1000.0)

if __name__ == "__main__":
    main()
