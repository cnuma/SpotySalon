#!/usr/bin/env python3
# -----------------------------------------------------------------------------
# Projet    : SpotySalon
# Fichier   : tools/test_radio.py (lancé sur le PC, jamais installé)
# Version   : v1.2  (2026-12-20)
# Signature : #cNumaProd
# Journal   : v1.0 logique de radio.py simulée (T20, D-17, D-20) : faux
#             mpg123 en mode commande (-R), faux fichiers de facade.py, du
#             hook et des réglages ; appuis, refus, arrêt, Spotify
#             prioritaire, veille, volume, échecs et reconnexion
#             v1.1 la dernière source l'emporte (D-28) : faux amixer, Spotify
#             muet pendant la radio, radio arrêtée quand Spotify est relancé
#             v1.2 radio au niveau de Spotify, suivi du volume du téléphone,
#             correction en dB (D-29)
# Usage     : python tools/test_radio.py . <dossier temporaire vide>
# -----------------------------------------------------------------------------
import sys, os, importlib.util, json, time
racine, tmp = sys.argv[1], os.path.abspath(sys.argv[2])
for d in ("run", "fa", "rl"):
    os.makedirs(f"{tmp}/{d}", exist_ok=True)

# Faux mpg123 : répond comme le mode commande (-R) d'après le lien chargé
FAUX = f"{tmp}/faux_mpg123.py"
open(FAUX, "w", encoding="utf-8").write(r'''
import sys, time
journal = open(sys.argv[1], "a", encoding="utf-8")
def dire(s): print(s, flush=True)
dire("@R MPG123 (ThOr) v10")
for ligne in sys.stdin:
    c = ligne.strip(); journal.write(c + "\n"); journal.flush()
    if c.startswith("VOLUME"): dire(f"@V {c.split()[1]}%")
    elif c == "QUIT": break
    elif c.startswith("LOAD "):
        url = c[5:]
        if "ko" in url: dire("@E Error opening stream: " + url)
        elif "lent" in url: pass
        else:
            dire("@S 1.0 3 48000 Joint-Stereo 0 384 2 0 0 0 128 0 1")
            if "coupe" in url:
                time.sleep(0.3); dire("@P 0")
            else:
                dire("@I ICY-META: StreamTitle='Artiste - Morceau';StreamUrl='';")
''')
CMDS = f"{tmp}/commandes.log"
AMIX = f"{tmp}/amixer.log"
FAUX_AMIXER = f"{tmp}/faux_amixer.py"
open(FAUX_AMIXER, "w", encoding="utf-8").write(
    "import sys\nopen(sys.argv[1], 'a').write(' '.join(sys.argv[2:]) + '\\n')\n")
py = sys.executable.replace("\\", "/")
os.environ.update({
    "RADIO_RUN_DIR": f"{tmp}/run", "RADIO_BOUTON": f"{tmp}/fa/bouton",
    "RADIO_FACADE": f"{tmp}/fa/etat", "RADIO_META": f"{tmp}/rl/meta.env",
    "RADIO_REGLAGES": f"{tmp}/reglages.json", "RADIO_ASOUND": f"{tmp}/asound.conf",
    "RADIO_MPG123": f'"{py}" "{FAUX.replace(chr(92), "/")}" "{CMDS.replace(chr(92), "/")}"',
    "RADIO_AMIXER": f'"{py}" "{FAUX_AMIXER.replace(chr(92), "/")}" "{AMIX.replace(chr(92), "/")}"',
})
spec = importlib.util.spec_from_file_location("radio", racine + "/rootfs/usr/local/bin/radio.py")
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
m.RELANCE_S = 0.2; m.CONNEXION_MAX_S = 1.0

ok = True
def verif(nom, cond):
    global ok; ok &= bool(cond); print(("OK " if cond else "KO ") + nom)
def ecrire(chemin, texte): open(chemin, "w", encoding="utf-8").write(texte)
def etat(): return m.lire_cles(f"{tmp}/run/etat")
appuis = [0]
def appui(n):
    appuis[0] += 1
    ecrire(f"{tmp}/fa/bouton", f"BOUTON={n}\nAPPUIS={appuis[0]}\nUPDATED_TS={int(time.time())}.{appuis[0]}\n")
def passes(radio, cond=lambda: False, duree=3.0):
    fin = time.monotonic() + duree
    while time.monotonic() < fin:
        radio.passe()
        if cond(): return True
        time.sleep(0.05)
    return cond()
def commandes():
    try: return open(CMDS, encoding="utf-8").read().split("\n")
    except OSError: return []
def reglages(correction=0, **boutons):
    b = {n: {"nom": "", "url": ""} for n in "234"}
    for n, (nom, url) in boutons.items(): b[n[2:]] = {"nom": nom, "url": url}
    ecrire(f"{tmp}/reglages.json", json.dumps({"version": 1, "veille": 15, "correction_radio": correction, "boutons": b}))
    t = time.time() + appuis[0] + 100 + correction; os.utime(f"{tmp}/reglages.json", (t, t))

# --- fonctions simples ---
verif("titre ICY extrait", m.titre_icy("@I ICY-META: StreamTitle='A - B';StreamUrl='x';") == "A - B")
verif("titre ICY vide", m.titre_icy("@I ICY-META: StreamTitle='';") == "")
verif("valeur sur une ligne", m.une_ligne("a\nb\r c") == "a b c")

# --- départ : ancien appui ignoré, pas de mélangeur ---
ecrire(f"{tmp}/fa/etat", "ETAT=marche\n")
ecrire(f"{tmp}/rl/meta.env", "STATE=stopped\n")
ecrire(f"{tmp}/asound.conf", "pcm.!default {\n  type plug\n  # type dmix\n}\n")
reglages(BP2=("France Inter", "http://ok/inter.mp3"), BP3=("Panne", "http://ko/panne.mp3"))
appui(2)
r = m.Radio()
passes(r, duree=0.3)
verif("démarrage : arrêt, ancien appui non rejoué", etat().get("ETAT") == "arret" and r.lecteur is None)
verif("stations lues (BP2, BP3), correction 0 dB", sorted(r.stations) == ["2", "3"] and r.correction == 0)
verif("sans volume Spotify connu : volume initial 50 % -> 3,16 %", r.volume == 3.16)
verif("conversion : Spotify 0 -> 0, 100 % -> 100, 56 % (36863) -> 4,87", m.volume_radio({"VOLUME": "0"}, 0) == 0 and m.volume_radio({"VOLUME": "65535"}, 0) == 100 and m.volume_radio({"VOLUME": "36863"}, 0) == 4.87)
verif("correction +6 dB : environ deux fois plus (9,72)", m.volume_radio({"VOLUME": "36863"}, 6) == 9.72)
verif("plafond à 100 %", m.volume_radio({"VOLUME": "65535"}, 20) == 100)
verif("mélangeur absent (dmix seulement en commentaire)", not m.melangeur_present())
appui(2); passes(r, duree=0.3)
verif("BP2 sans mélangeur : refusé, message", r.lecteur is None and etat().get("MESSAGE2") == "melangeur absent")
ecrire(f"{tmp}/asound.conf", "pcm.dacpartage {\n  type dmix\n}\n")
verif("dmix sans périphérique radio : refusé", not m.melangeur_present())
ecrire(f"{tmp}/asound.conf", "pcm.dacpartage {\n  type dmix\n}\npcm.radio {\n  type plug\n}\n")
verif("mélangeur et périphérique radio présents", m.melangeur_present())

# --- station absente ---
appui(4); passes(r, duree=0.3)
verif("BP4 sans station : message, rien ne joue", r.lecteur is None and etat().get("MESSAGE1") == "BP4 : aucune")

# --- lecture normale ---
appui(2)
verif("BP2 : connexion puis lecture", passes(r, lambda: etat().get("ETAT") == "lecture"))
verif("état : station et bouton", etat().get("STATION") == "France Inter" and etat().get("BOUTON") == "2")
verif("titre ICY écrit", passes(r, lambda: etat().get("TITRE") == "Artiste - Morceau"))
c = commandes()
verif("mpg123 : SILENCE, VOLUME 3.16, LOAD du lien", c[:3] == ["SILENCE", "VOLUME 3.16", "LOAD http://ok/inter.mp3"])
ecrire(f"{tmp}/rl/meta.env", "STATE=stopped\nVOLUME=36863\n")
verif("volume changé sur le téléphone : la radio suit (VOLUME 4.87)", passes(r, lambda: "VOLUME 4.87" in commandes()))
reglages(correction=6, BP2=("France Inter", "http://ok/inter.mp3"), BP3=("Panne", "http://ko/panne.mp3"))
r.dernier_reglages = 0
verif("correction +6 dB sur la page : VOLUME 9.72 envoyé", passes(r, lambda: "VOLUME 9.72" in commandes()))
n_v = commandes().count("VOLUME 9.72"); passes(r, duree=0.5)
verif("volume inchangé : rien de renvoyé", commandes().count("VOLUME 9.72") == n_v)
ecrire(f"{tmp}/rl/meta.env", "STATE=stopped\n")

# --- second appui = arrêt (D-20) ---
proc = r.lecteur.proc
appui(2); passes(r, duree=0.3)
verif("BP2 de nouveau : arrêt, mpg123 terminé", etat().get("ETAT") == "arret" and r.lecteur is None and proc.poll() is not None)

verif("Spotify remis à 100 % au démarrage et à chaque arrêt", open(AMIX).read().split("\n").count("sset Spotify 100%") >= 2)
# --- la dernière source l'emporte (D-28) ---
def amix(): return open(AMIX).read().split("\n")
ecrire(f"{tmp}/rl/meta.env", "STATE=playing\nLIBRESPOT_PID=abc\n")
passes(r, duree=0.3)
n = len(amix()) - 1; appui(2)
verif("Spotify joue : BP2 lance la radio", passes(r, lambda: etat().get("ETAT") == "lecture"))
verif("Spotify rendu muet (sset Spotify 0%)", "sset Spotify 0%" in amix()[n:])
ecrire(f"{tmp}/rl/meta.env", "STATE=playing\nLIBRESPOT_PID=abc\nTITLE=suivant\n")
r.derniere_garde = 0; passes(r, duree=0.5)
verif("changement de morceau Spotify (toujours playing) : radio gardée, pas de garde", etat().get("ETAT") == "lecture" and amix()[-2] == "sset Spotify 0%")
proc = r.lecteur.proc
appui(2); passes(r, duree=0.3)
verif("second appui : radio arrêtée, Spotify audible", etat().get("ETAT") == "arret" and proc.poll() is not None and amix()[-2] == "sset Spotify 100%")
appui(3); passes(r, lambda: r.lecteur is not None and r.echecs == 0, 1)
appui(2); passes(r, lambda: etat().get("ETAT") == "lecture" and etat().get("BOUTON") == "2")
verif("changement de station pendant Spotify : reste muet", amix()[-2] == "sset Spotify 0%")
ecrire(f"{tmp}/rl/meta.env", "STATE=paused\nLIBRESPOT_PID=abc\n"); passes(r, duree=0.3)
proc = r.lecteur.proc
ecrire(f"{tmp}/rl/meta.env", "STATE=playing\nLIBRESPOT_PID=abc\n"); passes(r, duree=0.3)
verif("Spotify relancé du téléphone (pause -> lecture) : radio arrêtée, Spotify audible",
      etat().get("ETAT") == "arret" and proc.poll() is not None and amix()[-2] == "sset Spotify 100%")
ecrire(f"{tmp}/rl/meta.env", "STATE=paused\nLIBRESPOT_PID=abc\n"); passes(r, duree=0.3)
appui(2)
verif("Spotify en pause : BP2 autorisé", passes(r, lambda: etat().get("ETAT") == "lecture"))
proc = r.lecteur.proc
ecrire(f"{tmp}/rl/meta.env", "STATE=playing\nLIBRESPOT_PID=abc\n")
passes(r, duree=0.3)
verif("Spotify reprend : radio arrêtée", etat().get("ETAT") == "arret" and proc.poll() is not None)
ecrire(f"{tmp}/rl/meta.env", "STATE=stopped\n")

# --- changement de station, puis échecs et abandon ---
n_ko = commandes().count("LOAD http://ko/panne.mp3")
appui(2); passes(r, lambda: etat().get("ETAT") == "lecture")
proc = r.lecteur.proc
appui(3); passes(r, duree=0.2)
verif("BP3 pendant BP2 : ancien mpg123 terminé", proc.poll() is not None)
verif("flux en panne : 3 essais puis arrêt et message",
      passes(r, lambda: etat().get("ETAT") == "arret", 4) and etat().get("MESSAGE2") == "indisponible")
verif("3 LOAD envoyés pour BP3", commandes().count("LOAD http://ko/panne.mp3") - n_ko == 3)

# --- flux coupé : reconnexion ---
reglages(correction=6, BP2=("Coupe", "http://ok/coupe.mp3"), BP3=("Lent", "http://ok/lent.mp3"))
r.dernier_reglages = 0; passes(r, duree=0.3)
n0 = commandes().count("LOAD http://ok/coupe.mp3")
appui(2)
verif("flux coupé après la lecture : reconnexion", passes(r, lambda: commandes().count("LOAD http://ok/coupe.mp3") >= n0 + 2))
passes(r, lambda: etat().get("ETAT") == "arret", 4)
verif("flux coupé à chaque fois : abandon au troisième échec", etat().get("ETAT") == "arret")

# --- pas de son : délai de connexion ---
appui(3)
verif("aucune réponse du flux : échec au bout du délai", passes(r, lambda: r.echecs >= 1, 3))
appui(3); passes(r, duree=0.3)
verif("BP3 pendant la reconnexion : arrêt", etat().get("ETAT") == "arret" and r.lecteur is None)

# --- veille (D-17) ---
reglages(correction=6, BP2=("France Inter", "http://ok/inter.mp3"))
r.dernier_reglages = 0; passes(r, duree=0.3)
ecrire(f"{tmp}/fa/etat", "ETAT=veille\n"); passes(r, duree=0.2)
appui(2); passes(r, duree=0.2)
ecrire(f"{tmp}/fa/etat", "ETAT=marche\n")
verif("appui en veille (réveil juste après) : la radio joue", passes(r, lambda: etat().get("ETAT") == "lecture"))
proc = r.lecteur.proc
ecrire(f"{tmp}/fa/etat", "ETAT=veille\n"); passes(r, duree=0.3)
verif("passage en veille : radio arrêtée", etat().get("ETAT") == "arret" and proc.poll() is not None)

# --- état réécrit régulièrement ---
ts = int(etat().get("UPDATED_TS", "0")); r.dernier_ecrit = 0; time.sleep(1.1); passes(r, duree=0.1)
verif("état réécrit (UPDATED_TS avance)", int(etat().get("UPDATED_TS", "0")) > ts)
r.couper()
print("RESULTAT", "OK" if ok else "KO")
sys.exit(0 if ok else 1)
