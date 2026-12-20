#!/usr/bin/env python3
# -----------------------------------------------------------------------------
# Projet    : SpotySalon
# Fichier   : tools/test_lcd_demarrage.py (lancé sur le PC, jamais installé)
# Version   : v1.0  (2026-12-19)
# Signature : #cNumaProd
# Journal   : v1.0 écran pendant le démarrage (T35, D-25) : lcd-watcher v1.6
#             avec un faux écran, phases écrites comme par facade.py v1.5,
#             puis « Pret » et veille (test H10)
# Usage     : python tools/test_lcd_demarrage.py . <dossier temporaire vide>
# -----------------------------------------------------------------------------
import sys, os, types, importlib.util
racine, tmp = sys.argv[1], sys.argv[2]
os.makedirs(tmp, exist_ok=True)

# Faux RPLCD et unidecode : l'écran garde ses deux lignes et son rétroéclairage
class FauxLCD:
    def __init__(s, **kw): s.lignes = [" " * 16, " " * 16]; s.backlight_enabled = kw.get("backlight_enabled"); s.cursor_pos = (0, 0)
    def create_char(s, *a): pass
    def clear(s): s.lignes = [" " * 16, " " * 16]
    def write_string(s, t): r, c = s.cursor_pos; l = s.lignes[r]; s.lignes[r] = (l[:c] + t + l[c + len(t):])[:16]
rplcd = types.ModuleType("RPLCD"); rplcd_i2c = types.ModuleType("RPLCD.i2c")
ecrans = []
def fabrique(**kw):
    e = FauxLCD(**kw); ecrans.append(e); return e
rplcd_i2c.CharLCD = fabrique; rplcd.i2c = rplcd_i2c
sys.modules["RPLCD"] = rplcd; sys.modules["RPLCD.i2c"] = rplcd_i2c
ud = types.ModuleType("unidecode"); ud.unidecode = lambda s: s; sys.modules["unidecode"] = ud

spec = importlib.util.spec_from_file_location("w", racine + "/rootfs/usr/local/bin/lcd-watcher.py")
w = importlib.util.module_from_spec(spec); spec.loader.exec_module(w)
w.ETAT_FILE = tmp + "/etat"; w.SPLASH_FLAG = tmp + "/splash_vu"
w.META_FILE = tmp + "/meta.env"; w.RAW_FILE = tmp + "/raw"
ok = True
def verif(nom, cond):
    global ok; ok &= bool(cond); print(("OK " if cond else "KO ") + nom)

# Fonctions pures
l1, l2 = w.boot_lines("ETAT=attente\nPHASE=heure\n", 42.7)
verif("ligne 1 : Demarrage + 0:42, 16 caractères", l1 == "Demarrage   0:42" and len(l1) == 16)
verif("phase heure", l2 == "Attente heure   ")
verif("phase reseau", w.boot_lines("PHASE=reseau", 5)[1].strip() == "Attente reseau")
verif("phase spotify", w.boot_lines("PHASE=spotify", 5)[1].strip() == "Lance Spotify...")
verif("phase inconnue", w.boot_lines("ETAT=attente", 5)[1].strip() == "Attente...")
verif("prêt", w.boot_lines("", 75, ready=True) == ("Demarrage   1:15", "Pret, en veille "))
verif("textes de 16 caractères au plus", all(len(t) <= 16 for t in w.BOOT_TEXT.values()))
verif("état attente lu", w.facade_state("ETAT=attente\nPHASE=heure\n") == "attente")

# Boucle principale : une suite d'états écrite entre deux passes
etapes = [
    ("ETAT=attente\nREVEILS=0\nPHASE=reseau\n", "reseau"),
    ("ETAT=attente\nREVEILS=0\nPHASE=heure\n", "heure"),
    ("ETAT=attente\nREVEILS=0\nPHASE=spotify\n", "spotify"),
    ("ETAT=veille\nREVEILS=0\n", "veille"),
    ("ETAT=veille\nREVEILS=0\n", "veille 2"),
]
vu = {}; i = [0]
w.uptime_s = lambda: 30.0
def faux_sleep(d):
    e = ecrans[0]
    if i[0] > 0:
        vu.setdefault(etapes[i[0] - 1][1], []).append((d, list(e.lignes), e.backlight_enabled))
    if i[0] >= len(etapes):
        raise KeyboardInterrupt
    open(w.ETAT_FILE, "w").write(etapes[i[0]][0]); i[0] += 1
w.time.sleep = faux_sleep
open(w.ETAT_FILE, "w").write(etapes[0][0]); i[0] = 1   # premier état avant la première passe
try:
    w.main()
except KeyboardInterrupt:
    pass
d, lignes, bl = vu["reseau"][0]
verif("réseau : écran allumé, Demarrage 0:30 / Attente reseau", bl and lignes == ["Demarrage   0:30", "Attente reseau  "])
verif("heure : Attente heure", vu["heure"][0][1][1] == "Attente heure   ")
verif("spotify : Lance Spotify...", vu["spotify"][0][1][1] == "Lance Spotify...")
d, lignes, bl = vu["veille"][0]
verif("fin d'attente : « Pret, en veille » pendant 2 s, écran allumé", d == w.READY_S and bl and lignes[1] == "Pret, en veille ")
d, lignes, bl = vu["veille 2"][0]
verif("puis veille : écran effacé, rétroéclairage éteint", bl is False and lignes == [" " * 16, " " * 16])
verif("veille suivante : pas de nouveau « Pret »", all(x[0] != w.READY_S for x in vu["veille 2"]))
print("RESULTAT", "OK" if ok else "KO")
sys.exit(0 if ok else 1)
