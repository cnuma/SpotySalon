#!/usr/bin/env python3
# -----------------------------------------------------------------------------
# Projet    : SpotySalon
# Fichier   : tools/test_facade.py (lancé sur le PC, jamais installé)
# Version   : v1.7  (2026-12-20)
# Signature : #cNumaProd
# Journal   : v1.0 logique de facade.py simulée (faux GPIO, faux meta.env) et
#             CRC comparé à nano/README.md (T16, test F1)
#             v1.1 veille après 15 min sans lecture (T24, D-14)
#             v1.2 boutons BP2 à BP4 : réveil, surbrillance, fichier bouton (T17, D-18)
#             v1.3 délai de veille lu dans le fichier de réglages (T18, D-19)
#             v1.4 attente de l'heure et de librespot avant toute trame ETAT
#                  (T33, D-24)
#             v1.5 phase du démarrage écrite pour l'écran (T35, D-25)
#             v1.6 radio en cours comptée comme une lecture, surbrillance
#                  qui suit la radio en cours (T20, D-17, D-21)
#             v1.7 appuis demandés par la page d'accueil (T38, D-29)
# Usage     : python tools/test_facade.py . <dossier temporaire vide>
# -----------------------------------------------------------------------------
import sys, os, importlib.util, time
racine, tmp = sys.argv[1], sys.argv[2]
os.makedirs(tmp + "/run", exist_ok=True); os.makedirs(tmp + "/rl", exist_ok=True)
os.environ["FACADE_RUN_DIR"] = tmp + "/run"
os.environ["FACADE_META"] = tmp + "/rl/meta.env"
os.environ["FACADE_REGLAGES"] = tmp + "/reglages.json"
os.environ["FACADE_RADIO"] = tmp + "/run/radio"
os.environ["FACADE_APPUI_PAGE"] = tmp + "/web-appui"
os.environ.pop("FACADE_INACTIVITE_S", None)
spec = importlib.util.spec_from_file_location("facade", racine + "/rootfs/usr/local/bin/facade.py")
f = importlib.util.module_from_spec(spec); spec.loader.exec_module(f)
ok = True
def verif(nom, cond):
    global ok; ok &= cond; print(("OK " if cond else "KO ") + nom)
verif("CRC ETAT 1 = 0x12 (README)", f.crc8((1,1)) == 0x12)
verif("CRC ETAT 0 = 0x15 (README)", f.crc8((1,0)) == 0x15)
bits = f.trame_bits(1,1); verif("trame 24 bits 01 01 12", int("".join(map(str,bits)),2) == 0x010112)
class Faux:
    def __init__(s): s.appui=False; s.trames=[]; s.bp={2:False,3:False,4:False}
    def ma_appuye(s): return s.appui
    def boutons_appuyes(s): return dict(s.bp)
    def envoyer(s,c,v): s.trames.append((c,v))
open(tmp+"/rl/meta.env","w").write("STATE=stopped\n")
L = Faux(); fa = f.Facade(L, pret=lambda: True)
lire = lambda: open(tmp+"/run/etat").read()
verif("démarrage en veille", "ETAT=veille" in lire())
fa.passe(); verif("niveau, surbrillance (aucune) puis état envoyés", L.trames[:3] == [(2,50),(3,255),(1,0)])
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
# --- v1.1 : veille après 15 min sans lecture (T24, D-14) ---
verif("délai d'inactivité : 15 min", f.INACTIVITE_S == 900)
il_y_a = lambda s_: time.monotonic() - s_
fa.derniere_activite = il_y_a(f.INACTIVITE_S + 1); fa.dernier_meta = 0; fa.passe()
verif("lecture en cours : reste en marche malgré le délai", fa.etat == "marche")
open(tmp+"/rl/meta.env","w").write("STATE=paused\n"); fa.dernier_meta = 0; fa.passe()
fa.derniere_activite = il_y_a(f.INACTIVITE_S - 60); fa.passe()
verif("pause depuis 14 min : reste en marche", fa.etat == "marche")
fa.derniere_activite = il_y_a(f.INACTIVITE_S + 1); fa.passe()
verif("pause depuis 15 min : veille, ETAT 0 envoyé", fa.etat == "veille" and "ETAT=veille" in lire() and L.trames[-1] == (1,0))
open(tmp+"/rl/meta.env","w").write("STATE=playing\n"); fa.dernier_meta = 0; fa.passe()
verif("reprise après la veille automatique -> marche", fa.etat == "marche")
open(tmp+"/rl/meta.env","w").write("STATE=stopped\n"); fa.dernier_meta = 0; fa.passe()
L.appui=True
for _ in range(4): fa.passe()
L.appui=False
for _ in range(4): fa.passe()
for _ in range(4): fa.passe()
L.appui=True
for _ in range(4): fa.passe()
L.appui=False
for _ in range(4): fa.passe()
verif("M/A -> marche sans lecture : délai repart de zéro", fa.etat == "marche")
fa.derniere_activite = il_y_a(f.INACTIVITE_S + 1); fa.passe()
verif("M/A sans lecture depuis 15 min : veille", fa.etat == "veille")
fa.passe()
verif("en veille : rien ne change", fa.etat == "veille")
# --- v1.2 : boutons BP2 à BP4 (T17, D-18) ---
verif("boutons lus : BP2 GPIO9, BP3 GPIO10, BP4 GPIO22", f.BOUTONS == {2:9, 3:10, 4:22})
lire_bp = lambda: open(tmp+"/run/bouton").read()
def appui(n, passes=4):
    L.bp[n]=True
    for _ in range(passes): fa.passe()
    L.bp[n]=False
    for _ in range(4): fa.passe()
L.bp[2]=True
for _ in range(2): fa.passe()
L.bp[2]=False
for _ in range(4): fa.passe()
verif("rebond de 2 passes sur BP2 ignoré", fa.etat == "veille" and not os.path.exists(tmp+"/run/bouton"))
r = fa.reveils; n = len(L.trames); appui(2)
verif("BP2 en veille -> marche (réveil, donc ampli)", fa.etat == "marche" and fa.reveils == r+1 and "ETAT=marche" in lire())
verif("BP2 : surbrillance 2 puis ETAT 1", L.trames[n:n+2] == [(3,2),(1,1)])
verif("BP2 : fichier bouton BOUTON=2 APPUIS=1", "BOUTON=2" in lire_bp() and "APPUIS=1" in lire_bp())
n = len(L.trames); appui(3)
verif("BP3 en marche : surbrillance 3, pas de nouveau réveil", L.trames[n:] == [(3,3)] and fa.reveils == r+1)
verif("BP3 : fichier bouton BOUTON=3 APPUIS=2", "BOUTON=3" in lire_bp() and "APPUIS=2" in lire_bp())
n = len(L.trames); appui(4, passes=200)
verif("BP4 maintenu longtemps : un seul appui", L.trames[n:] == [(3,4)] and "APPUIS=3" in lire_bp())
fa.derniere_activite = il_y_a(f.INACTIVITE_S - 60); appui(4)
verif("appui en marche : le délai de veille repart", fa.etat == "marche" and time.monotonic() - fa.derniere_activite < 5)
fa.derniere_activite = il_y_a(f.INACTIVITE_S + 1); n = len(L.trames); fa.passe()
verif("veille automatique : surbrillance effacée puis ETAT 0", fa.etat == "veille" and L.trames[n:] == [(3,255),(1,0)] and fa.surbrillance == 255)
L.bp[2]=True; L.bp[4]=True
for _ in range(4): fa.passe()
L.bp[2]=False; L.bp[4]=False
for _ in range(4): fa.passe()
verif("BP2 et BP4 ensemble : deux appuis comptés, marche", fa.etat == "marche" and "APPUIS=6" in lire_bp())
n = len(L.trames); fa.dernier_niveau = 0; fa.passe()
verif("rappel périodique : niveau puis surbrillance", L.trames[n:n+2] == [(2,50),(3,fa.surbrillance)])
# --- v1.3 : délai lu dans le fichier de réglages (T18, D-19) ---
import json as _json
def reglages(contenu):
    open(tmp+"/reglages.json","w",encoding="utf-8").write(contenu)
    t = time.time() + len(L.trames)        # date de fichier toujours différente
    os.utime(tmp+"/reglages.json", (t, t))
    fa.dernier_reglages = 0; fa.passe()
verif("sans fichier : 15 min", fa.inactivite == 900)
reglages(_json.dumps({"veille": 5}))
verif("fichier veille 5 : délai 5 min, relu sans redémarrage", fa.inactivite == 300)
open(tmp+"/rl/meta.env","w").write("STATE=paused\n"); fa.dernier_meta = 0; fa.passe()
fa.derniere_activite = il_y_a(301); fa.passe()
verif("pause depuis 5 min avec délai 5 min : veille", fa.etat == "veille")
appui(2)
reglages(_json.dumps({"veille": "jamais"}))
verif("fichier « jamais » : pas de délai", fa.inactivite is None)
fa.derniere_activite = il_y_a(10 * 3600); fa.passe()
verif("« jamais » : reste en marche après 10 h sans lecture", fa.etat == "marche")
for mauvais in ('{"veille": 3}', '{"veille": 121}', '{"veille": true}', '{"veille": "15"}', '[1]', 'pas du json'):
    reglages('{"veille": 60}'); reglages(mauvais)
    verif(f"fichier invalide {mauvais!r} : 15 min", fa.inactivite == 900)
os.remove(tmp+"/reglages.json"); fa.dernier_reglages = 0; fa.passe()
verif("fichier supprimé : 15 min", fa.inactivite == 900)
# --- v1.4 : attente de l'heure et de librespot (T33, D-24) ---
verif("CRC ATTENTE 1 (README : 04 01 53)", f.crc8((4,1)) == 0x53)
pret = [False]; phase = ["reseau"]
L = Faux(); fa = f.Facade(L, pret=lambda: pret[0], phase=lambda: phase[0])
verif("attente : ETAT=attente PHASE=reseau pour l'écran", "ETAT=attente" in lire() and "PHASE=reseau" in lire())
fa.passe()
verif("attente : ATTENTE 1 envoyée, aucune trame ETAT", L.trames == [(4,1)])
phase[0] = "heure"; fa.dernier_pret = 0; fa.passe()
verif("phase heure écrite", "PHASE=heure" in lire() and "ETAT=attente" in lire())
phase[0] = "spotify"; fa.dernier_pret = 0; fa.passe()
verif("phase spotify écrite", "PHASE=spotify" in lire())
L.appui=True
for _ in range(10): fa.passe()
verif("attente : M/A ignoré", fa.etat == "veille" and all(c != 1 for c,_ in L.trames))
L.bp[3]=True
for _ in range(10): fa.passe()
verif("attente : BP3 ignoré", fa.etat == "veille" and all(c not in (1,3) for c,_ in L.trames))
open(tmp+"/rl/meta.env","w").write("STATE=playing\n"); fa.dernier_meta = 0
for _ in range(3): fa.passe()
verif("attente : lecture ignorée", fa.etat == "veille")
n = len(L.trames); fa.dernier_vivant = time.monotonic() - 3; fa.passe()
verif("attente : ATTENTE répétée toutes les 2 s", L.trames[n:] == [(4,1)])
open(tmp+"/rl/meta.env","w").write("STATE=stopped\n")
pret[0] = True; fa.dernier_pret = 0; n = len(L.trames); fa.passe()
verif("heure OK : niveau, surbrillance puis ETAT 0, en veille", L.trames[n:] == [(2,50),(3,255),(1,0)] and fa.etat == "veille")
verif("heure OK : fichier en ETAT=veille, sans PHASE", "ETAT=veille" in lire() and "PHASE" not in lire())
for _ in range(10): fa.passe()
verif("M/A et BP3 tenus pendant la fin de l'attente : pas d'appui compté", fa.etat == "veille")
L.appui=False; L.bp[3]=False
for _ in range(4): fa.passe()
L.appui=True
for _ in range(4): fa.passe()
verif("après l'attente : M/A -> marche", fa.etat == "marche")
pret[0] = False; fa.dernier_pret = 0; fa.passe()
verif("attente sans retour (raspotify relancé ensuite)", not fa.attente and fa.etat == "marche")
# phase réelle : lecture de /proc/net/route simulée par la fonction elle-même
verif("phase_demarrage rend une phase connue", f.phase_demarrage() in ("reseau", "heure", "spotify"))
L = Faux(); fa = f.Facade(L, pret=lambda: True, phase=lambda: "reseau")
verif("service relancé, Pi prêt : pas d'attente ni de phase", not fa.attente and "ETAT=veille" in lire() and "PHASE" not in lire())
# --- v1.6 : radio en cours (T20, D-17) ---
def radio(etat, age=0):
    open(tmp+"/run/radio","w").write(f"ETAT={etat}\nUPDATED_TS={int(time.time()) - age}\n")
open(tmp+"/rl/meta.env","w").write("STATE=paused\n")
if fa.etat != "marche": appui(2)
radio("lecture"); fa.dernier_meta = 0; fa.derniere_activite = il_y_a(901); fa.passe()
verif("radio en lecture : reste en marche malgré le délai", fa.etat == "marche")
radio("connexion"); fa.dernier_meta = 0; fa.derniere_activite = il_y_a(901); fa.passe()
verif("radio en connexion : reste en marche", fa.etat == "marche")
radio("lecture", age=60); fa.dernier_meta = 0; fa.derniere_activite = il_y_a(901); fa.passe()
verif("état de radio périmé (service arrêté) : veille", fa.etat == "veille")
radio("lecture"); fa.dernier_meta = 0; fa.passe()
verif("radio qui démarre en veille -> marche", fa.etat == "marche")
radio("arret"); fa.dernier_meta = 0; fa.derniere_activite = il_y_a(901); fa.passe()
verif("radio arrêtée depuis le délai : veille", fa.etat == "veille")
# --- v1.6 : surbrillance qui suit la radio (D-21) ---
def radio_b(etat, b, age=0):
    open(tmp+"/run/radio","w").write(f"ETAT={etat}\nBOUTON={b}\nUPDATED_TS={int(time.time()) - age}\n")
radio_b("arret", ""); appui(3)
verif("appui BP3 : surbrillance 3 tout de suite", fa.surbrillance == 3 and (3,3) in L.trames)
fa.dernier_meta = 0; fa.passe()
verif("radio pas encore lancée, moins de 3 s après l'appui : surbrillance gardée", fa.surbrillance == 3)
radio_b("lecture", "3"); fa.dernier_bouton = il_y_a(10); fa.dernier_meta = 0; fa.passe()
verif("radio BP3 en lecture : surbrillance 3 gardée", fa.surbrillance == 3)
n = len(L.trames); radio_b("arret", ""); fa.dernier_meta = 0; fa.passe()
verif("radio arrêtée (Spotify, second appui, échec) : surbrillance effacée", fa.surbrillance == 255 and L.trames[n:] [:1] == [(3,255)])
n = len(L.trames); fa.dernier_meta = 0; fa.passe()
verif("pas de trame répétée quand rien ne change", not any(t[0] == 3 for t in L.trames[n:]))
radio_b("connexion", "2"); fa.dernier_meta = 0; fa.passe()
verif("radio BP2 en connexion : surbrillance 2", fa.surbrillance == 2)
radio_b("lecture", "2", age=60); fa.dernier_meta = 0; fa.passe()
verif("état de radio périmé : surbrillance effacée", fa.surbrillance == 255)
# --- v1.7 : appuis demandés par la page d'accueil (T38, D-29) ---
ident = [0]
def page(demande, age=0):
    ident[0] += 1
    open(tmp+"/web-appui","w").write(f"APPUI={demande}\nID=id{ident[0]}\nUPDATED_TS={int(time.time()) - age}\n")
def passe_page():
    fa.dernier_appui_page = 0; fa.passe()
page("2")
L = Faux(); fa = f.Facade(L, pret=lambda: True)
appuis0 = fa.appuis; passe_page()
verif("page : demande déjà là au démarrage du service, pas rejouée", fa.appuis == appuis0 and fa.etat == "veille")
radio_b("arret", "")
r = fa.reveils; n = len(L.trames); page("3"); passe_page()
verif("page BP3 en veille : marche (réveil), surbrillance 3, ETAT 1", fa.etat == "marche" and fa.reveils == r+1
      and L.trames[n:n+2] == [(3,3),(1,1)])
verif("page BP3 : fichier bouton BOUTON=3 pour radio.py", "BOUTON=3" in lire_bp())
n = len(L.trames); passe_page(); passe_page()
verif("page : même demande relue, traitée une seule fois", not any(t[0] == 3 for t in L.trames[n:]))
a = fa.appuis; page("4", age=30); passe_page()
verif("page : demande de plus de 10 s ignorée", fa.appuis == a)
for d in ("5", "1", "", "x"):
    page(d); passe_page()
verif("page : demandes inconnues (5, 1, vide, x) ignorées", fa.appuis == a)
radio_b("arret", ""); page("arret"); passe_page()
verif("page arret sans radio en cours : rien", fa.appuis == a)
radio_b("lecture", "2"); page("arret"); passe_page()
verif("page arret pendant la radio BP2 : second appui sur BP2", fa.appuis == a+1 and "BOUTON=2" in lire_bp())
pret = [False]
L = Faux(); fa = f.Facade(L, pret=lambda: pret[0], phase=lambda: "heure")
a = fa.appuis; page("2"); fa.dernier_pret = 0; fa.passe(); fa.passe()
verif("page pendant l'attente de l'heure : ignorée", fa.appuis == a and fa.etat == "veille")
pret[0] = True; fa.dernier_pret = 0; fa.passe(); passe_page()
verif("page : demande faite pendant l'attente non rejouée après", fa.appuis == a)
os.remove(tmp+"/web-appui"); passe_page()
verif("page : fichier absent (reglages-web arrêté), rien", fa.appuis == a)
print("RESULTAT", "OK" if ok else "KO")
sys.exit(0 if ok else 1)
