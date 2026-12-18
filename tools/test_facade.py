#!/usr/bin/env python3
# -----------------------------------------------------------------------------
# Projet    : SpotySalon
# Fichier   : tools/test_facade.py (lancé sur le PC, jamais installé)
# Version   : v1.0  (2026-12-18)
# Signature : #cNumaProd
# Journal   : v1.0 logique de facade.py simulée (faux GPIO, faux meta.env) et
#             CRC comparé à nano/README.md (T16, test F1)
# Usage     : python tools/test_facade.py . <dossier temporaire vide>
# -----------------------------------------------------------------------------
import sys, os, importlib.util, time
racine, tmp = sys.argv[1], sys.argv[2]
os.makedirs(tmp + "/run", exist_ok=True); os.makedirs(tmp + "/rl", exist_ok=True)
os.environ["FACADE_RUN_DIR"] = tmp + "/run"
os.environ["FACADE_META"] = tmp + "/rl/meta.env"
spec = importlib.util.spec_from_file_location("facade", racine + "/rootfs/usr/local/bin/facade.py")
f = importlib.util.module_from_spec(spec); spec.loader.exec_module(f)
ok = True
def verif(nom, cond):
    global ok; ok &= cond; print(("OK " if cond else "KO ") + nom)
verif("CRC ETAT 1 = 0x12 (README)", f.crc8((1,1)) == 0x12)
verif("CRC ETAT 0 = 0x15 (README)", f.crc8((1,0)) == 0x15)
bits = f.trame_bits(1,1); verif("trame 24 bits 01 01 12", int("".join(map(str,bits)),2) == 0x010112)
class Faux:
    def __init__(s): s.appui=False; s.trames=[]
    def ma_appuye(s): return s.appui
    def envoyer(s,c,v): s.trames.append((c,v))
open(tmp+"/rl/meta.env","w").write("STATE=stopped\n")
L = Faux(); fa = f.Facade(L)
lire = lambda: open(tmp+"/run/etat").read()
verif("démarrage en veille", "ETAT=veille" in lire())
fa.passe(); verif("niveau puis état envoyés", L.trames[:2] == [(2,50),(1,0)])
L.appui=True
for _ in range(2): fa.passe()
verif("rebond de 2 passes ignoré", fa.etat == "veille")
fa.passe(); verif("appui M/A -> marche", fa.etat == "marche" and "ETAT=marche" in lire() and "REVEILS=1" in lire())
verif("trame ETAT 1 envoyée", L.trames[-1] == (1,1))
for _ in range(5): fa.passe()
verif("appui maintenu : pas de nouvelle bascule", fa.etat == "marche")
L.appui=False
for _ in range(4): fa.passe()
L.appui=True
for _ in range(4): fa.passe()
verif("second appui -> veille", fa.etat == "veille")
L.appui=False
for _ in range(4): fa.passe()
open(tmp+"/rl/meta.env","w").write("STATE=playing\nLIBRESPOT_PID=abc\n")
fa.dernier_meta = 0; fa.passe()
verif("lecture lancée -> marche", fa.etat == "marche" and "REVEILS=2" in lire())
L.appui=True
for _ in range(4): fa.passe()
L.appui=False
for _ in range(4): fa.passe()
fa.dernier_meta = 0; fa.passe()
verif("veille par M/A pendant la lecture : reste en veille", fa.etat == "veille")
open(tmp+"/rl/meta.env","w").write("STATE=paused\n"); fa.dernier_meta = 0; fa.passe()
open(tmp+"/rl/meta.env","w").write("STATE=playing\n"); fa.dernier_meta = 0; fa.passe()
verif("reprise après pause -> marche", fa.etat == "marche")
n = len(L.trames); fa.dernier_vivant = time.monotonic() - 3; fa.passe()
verif("état renvoyé après 2 s", len(L.trames) == n+1 and L.trames[-1] == (1,1))
print("RESULTAT", "OK" if ok else "KO")
sys.exit(0 if ok else 1)
