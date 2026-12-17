#!/usr/bin/env python3
# -----------------------------------------------------------------------------
# Project   : Boot Splash on LCD (HD44780 I²C) for #cNumaProd
# File      : /usr/local/bin/lcd-splash.py
# Version   : v1.0  (2025-09-09)
# Signature : #cNumaProd
# -----------------------------------------------------------------------------
import time, re
from RPLCD.i2c import CharLCD

COLS=16
LCD_ADDR=0x27   # mets 0x3f si besoin
LCD_BUS=1

def read_release():
    data = {"VERSION":"v?.?", "BUILD_DATE":"(unknown)"}
    try:
        with open("/etc/cnuma-release","r",encoding="utf-8") as f:
            for line in f:
                m=re.match(r'(VERSION|BUILD_DATE)=(.*)\s*$', line.strip())
                if m:
                    data[m.group(1)] = m.group(2)
    except Exception:
        pass
    return data

def main():
    meta = read_release()
    line1 = "#cNumaProd".ljust(COLS)[:COLS]
    line2 = f"{meta['VERSION']}  {meta['BUILD_DATE'][0:5]}".ljust(COLS)[:COLS]  # ex: v1.3  2025-
    # Tu peux aussi faire court: v1.3 09-09 si tu préfères
    lcd = CharLCD(i2c_expander='PCF8574', address=LCD_ADDR, port=LCD_BUS,
                  cols=COLS, rows=2, charmap='A02', auto_linebreaks=False)
    lcd.cursor_pos=(0,0); lcd.write_string(line1)
    lcd.cursor_pos=(1,0); lcd.write_string(line2)
    time.sleep(3)  # affichage 3s
    # Laisser l'écran tel quel, le watcher réécrira par-dessus
if __name__=="__main__":
    try: main()
    except KeyboardInterrupt: pass
