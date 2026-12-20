#!/usr/bin/env python3
# -----------------------------------------------------------------------------
# Project   : Boot Splash on LCD (HD44780 I²C) for #cNumaProd
# File      : /usr/local/bin/lcd-splash.py
# Version   : v1.3  (2026-12-19)
# Signature : #cNumaProd
# Changelog : v1.0 boot splash (version + start of build date)
#             v1.1 line 2 = version + deployed commit (SHA written by
#                  tools/deploy.ps1, G5); "*" when deployed with uncommitted
#                  files (+modif); old format kept when SHA is absent
#             v1.2 boot in standby (D-12): blank screen and backlight off as
#                  early as possible; the splash moved to lcd-watcher (first
#                  wake after power-up). Waits up to 15 s for /dev/i2c-1.
#             v1.3 boot phases (T35, D-25): "Demarrage" / "Systeme..." with
#                  the backlight on, until lcd-watcher shows the next phase
#                  (network, clock, Spotify) and blanks the screen in standby
# -----------------------------------------------------------------------------
import os, time
from RPLCD.i2c import CharLCD

COLS=16
LCD_ADDR=0x27   # mets 0x3f si besoin
LCD_BUS=1
I2C_DEV=f"/dev/i2c-{LCD_BUS}"

def main():
    limite = time.monotonic() + 15
    while not os.path.exists(I2C_DEV) and time.monotonic() < limite:
        time.sleep(0.2)
    lcd = CharLCD(i2c_expander='PCF8574', address=LCD_ADDR, port=LCD_BUS,
                  cols=COLS, rows=2, charmap='A02', auto_linebreaks=False,
                  backlight_enabled=True)
    lcd.clear()
    lcd.cursor_pos = (0, 0); lcd.write_string("Demarrage".ljust(COLS))
    lcd.cursor_pos = (1, 0); lcd.write_string("Systeme...".ljust(COLS))
    lcd.backlight_enabled = True
    # lcd-watcher prend la suite : phases du démarrage, puis veille (D-25)
if __name__=="__main__":
    try: main()
    except KeyboardInterrupt: pass
