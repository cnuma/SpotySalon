#!/usr/bin/env python3
# -----------------------------------------------------------------------------
# Projet    : SpotySalon
# Fichier   : tools/test_watcher.py (lancé sur le PC, jamais installé)
# Version   : v1.1  (2026-12-20)
# Signature : #cNumaProd
# Journal   : v1.0 lcd-watcher.py simulé avec un faux écran (RPLCD et
#             unidecode remplacés) : écran Spotify, radio (station, titre,
#             connexion), message de refus, priorité de Spotify, veille,
#             état de radio périmé (T20, D-17, D-20)
#             v1.1 radio affichée même si Spotify joue (D-28)
# Usage     : python tools/test_watcher.py . <dossier temporaire vide>
# -----------------------------------------------------------------------------
import sys, os, types, threading, time, importlib.util
racine, tmp = sys.argv[1], os.path.abspath(sys.argv[2])

class FauxLCD:
    def __init__(self, **k):
        self.lignes = [" " * 16, " " * 16]; self.cursor_pos = (0, 0); self.backlight_enabled = False
    def create_char(self, *a): pass
    def clear(self): self.lignes = [" " * 16, " " * 16]
    def write_string(self, s):
        l, c = self.cursor_pos
        self.lignes[l] = (self.lignes[l][:c] + s + self.lignes[l][c + len(s):])[:16]
ecran = {}
def fabrique(**k):
    ecran["lcd"] = FauxLCD(**k); return ecran["lcd"]
rplcd = types.ModuleType("RPLCD"); rplcd_i2c = types.ModuleType("RPLCD.i2c"); rplcd_i2c.CharLCD = fabrique
sys.modules.update({"RPLCD": rplcd, "RPLCD.i2c": rplcd_i2c})
ud = types.ModuleType("unidecode"); ud.unidecode = lambda s: s; sys.modules["unidecode"] = ud

spec = importlib.util.spec_from_file_location("watcher", racine + "/rootfs/usr/local/bin/lcd-watcher.py")
w = importlib.util.module_from_spec(spec); spec.loader.exec_module(w)
for d in ("rl", "fa", "ra"):
    os.makedirs(f"{tmp}/{d}", exist_ok=True)
w.RAW_FILE = f"{tmp}/rl/lcd_raw.txt"; w.META_FILE = f"{tmp}/rl/meta.env"
w.ETAT_FILE = f"{tmp}/fa/etat"; w.SPLASH_FLAG = f"{tmp}/fa/splash_vu"
w.RADIO_FILE = f"{tmp}/ra/etat"
open(w.SPLASH_FLAG, "w").close()        # pas de splash

ok = True
def verif(nom, cond):
    global ok; ok &= bool(cond); print(("OK " if cond else "KO ") + nom)
def ecrire(chemin, texte): open(chemin, "w", encoding="utf-8").write(texte)
def radio(etat, station="France Inter", titre="", m1="", m2="", mts=0, age=0):
    ecrire(w.RADIO_FILE, f"ETAT={etat}\nBOUTON=2\nSTATION={station}\nTITRE={titre}\n"
           f"MESSAGE1={m1}\nMESSAGE2={m2}\nMESSAGE_TS={mts}\nUPDATED_TS={int(time.time()) - age}\n")
def lignes(attente=1.3):
    time.sleep(attente); return list(ecran["lcd"].lignes)

ecrire(w.ETAT_FILE, "ETAT=marche\n")
ecrire(w.META_FILE, "STATE=stopped\n")
threading.Thread(target=w.main, daemon=True).start()
verif("repos : SpotiPi - Salon", lignes()[0].startswith("SpotiPi - Salon"))
radio("connexion")
l = lignes(); verif("radio en connexion : station, Connexion...", l[0].startswith("France Inter") and l[1].startswith("Connexion..."))
radio("lecture")
verif("radio sans titre : En direct", lignes()[1].startswith("En direct"))
radio("lecture", titre="Artiste - Titre")
verif("radio avec titre court : titre affiché", lignes()[1].startswith("Artiste - Titre"))
radio("lecture", titre="Un titre beaucoup plus long que seize caracteres")
a = lignes(0.6)[1]; b = lignes(2.0)[1]
verif("titre long : défile", a != b)
ecrire(w.META_FILE, "STATE=paused\nTITLE=Chanson\nARTIST=Groupe\nDURATION_MS=1000\n")
verif("Spotify en pause, radio en cours : écran radio", lignes()[0].startswith("France Inter"))
ecrire(w.META_FILE, "STATE=playing\nTITLE=Chanson\nARTIST=Groupe\nDURATION_MS=200000\nPOSITION_MS=0\nUPDATED_TS=%d\n" % time.time())
l = lignes(); verif("Spotify joue (rendu muet) et radio en cours : écran radio (D-28)", l[0].startswith("France Inter"))
radio("arret", station="", m1="BP4 : aucune", m2="station reglee", mts=int(time.time()))
l = lignes(0.8); verif("message affiché", l[0].startswith("BP4 : aucune") and l[1].startswith("station reglee"))
l = lignes(3.5); verif("message effacé au bout de 3 s : retour à Spotify", l[0].startswith("Vol:"))
ecrire(w.META_FILE, "STATE=stopped\n")
radio("lecture", age=60)
verif("état de radio périmé (service arrêté) : écran de repos", lignes()[0].startswith("SpotiPi - Salon"))
radio("lecture", titre="Artiste - Titre")
lignes()
ecrire(w.ETAT_FILE, "ETAT=veille\n")
l = lignes(); verif("veille : écran vide, rétroéclairage éteint", l == [" " * 16] * 2 and ecran["lcd"].backlight_enabled is False)
ecrire(w.ETAT_FILE, "ETAT=marche\n")
l = lignes(); verif("réveil avec radio en cours : écran radio redessiné", l[0].startswith("France Inter") and l[1].startswith("Artiste - Titre"))
print("RESULTAT", "OK" if ok else "KO")
sys.exit(0 if ok else 1)
