#!/usr/bin/env python3
# -----------------------------------------------------------------------------
# Projet    : SpotySalon
# Fichier   : tools/test_reglages.py (lancé sur le PC, jamais installé)
# Version   : v1.5  (2026-12-20)
# Signature : #cNumaProd
# Journal   : v1.0 contrôles, page web (vrai serveur sur 127.0.0.1) et
#             sauvegarde sur une fausse couche réelle (T18, D-15, D-16, D-19)
#             v1.1 liens non MP3 refusés par la page, lus s'ils sont déjà
#             enregistrés (T20, D-20)
#             v1.2 liens testés par un faux mpg123 : bouton « Tester sur le
#             boîtier », refus à l'enregistrement, « Écouter ici » (D-21)
#             v1.3 test automatique par /tester (en-tête exigé, multitâche)
#             v1.4 correction du niveau de la radio en dB (D-29)
#             v1.5 page d'accueil (T38) : réglages sur /reglages, /etat
#             (Spotify, radio, rien), volume du DAC par un faux amixer,
#             appuis déposés pour facade.py, en-tête exigé
# Usage     : python tools/test_reglages.py . <dossier temporaire vide>
# -----------------------------------------------------------------------------
import sys, os, json, threading, importlib.util, urllib.request, urllib.parse, urllib.error
racine, tmp = sys.argv[1], sys.argv[2]
os.environ.update({
    "REGLAGES_SIMULATION": "1",
    "REGLAGES_FICHIER": tmp + "/surcouche/etc/spotysalon/reglages.json",
    "REGLAGES_DEMANDE": tmp + "/run-web/demande.json",
    "REGLAGES_RESULTAT": tmp + "/run-sauver/resultat",
    "REGLAGES_COUCHE": tmp + "/couche",
    "REGLAGES_COUCHE_FICHIER": tmp + "/couche/etc/spotysalon/reglages.json",
    "REGLAGES_META": tmp + "/rl/meta.env",
    "REGLAGES_RADIO": tmp + "/radio/etat",
    "REGLAGES_FACADE": tmp + "/sps/etat",
    "REGLAGES_APPUI": tmp + "/run-web/appui",
})
for d in ("rl", "radio", "sps"):
    os.makedirs(tmp + "/" + d, exist_ok=True)
# Faux amixer -c 1 [-q] sget|sset 'D10s ' [N] : valeur gardée dans un fichier
FAUX_AMIXER = os.path.abspath(tmp + "/faux_amixer.py").replace("\\", "/")
open(FAUX_AMIXER, "w", encoding="utf-8").write('''import sys, os
f = os.path.join(os.path.dirname(os.path.abspath(__file__)), "dac")
a = [x for x in sys.argv[1:] if x not in ("-q",)][2:]
if a[1] != "D10s ": print("Unable to find simple control", file=sys.stderr); sys.exit(1)
if os.path.exists(f + ".panne"): sys.exit(1)
if a[0] == "sset": open(f, "w").write(a[2])
v = int(open(f).read()) if os.path.exists(f) else 127
if a[0] == "sget":
    print("Simple mixer control 'D10s ',0\\n  Limits: Playback 0 - 127")
    print(f"  Mono: Playback {v} [{round(v*100/127)}%] [{v-127}.00dB] [on]")
''')
os.environ["REGLAGES_AMIXER"] = f'"{sys.executable.replace(chr(92), "/")}" "{FAUX_AMIXER}" -c 1'
os.makedirs(tmp + "/couche", exist_ok=True)
# Faux mpg123 -v -t : lisible sauf si le lien contient « ko » ou « lent »
FAUX = os.path.abspath(tmp + "/faux_mpg123.py").replace("\\", "/")
open(FAUX, "w", encoding="utf-8").write("""import sys, time
url = sys.argv[-1]
if "lent" in url: time.sleep(30)
if "ko" in url:
    print("[src/libmpg123/libmpg123.c:691] error: Cannot open stream", file=sys.stderr); sys.exit(1)
print("Playing MPEG stream 1 of 1: x.mp3 ...", file=sys.stderr)
print("MPEG 1.0 L III cbr128 48000 j-s", file=sys.stderr)
""")
os.environ["REGLAGES_MPG123"] = f'"{sys.executable.replace(chr(92), "/")}" "{FAUX}" -v -t -n 40'
spec = importlib.util.spec_from_file_location("reglages", racine + "/rootfs/usr/local/bin/reglages.py")
g = importlib.util.module_from_spec(spec); spec.loader.exec_module(g)
ok = True
def verif(nom, cond):
    global ok; ok &= bool(cond); print(("OK " if cond else "KO ") + nom)

# --- Contrôles des valeurs ---
bon = {"veille": 20, "correction_radio": -3, "boutons": {
    "2": {"nom": "France Inter", "url": "https://icecast.radiofrance.fr/franceinter-midfi.mp3"},
    "3": {"nom": "", "url": ""}, "4": {"nom": "FIP", "url": "http://exemple.test/fip"}}}
r, err = g.valider(bon)
verif("réglages valides acceptés", not err and r["veille"] == 20 and r["boutons"]["3"] == {"nom": "", "url": ""})
verif("« jamais » accepté", not g.valider(dict(bon, veille="jamais"))[1])
verif("délai donné en texte (formulaire) accepté", g.valider(dict(bon, veille="120"))[0]["veille"] == 120)
for nom, d in [("délai 4 min", dict(bon, veille=4)), ("délai 121 min", dict(bon, veille=121)),
               ("délai vrai/faux", dict(bon, veille=True)), ("délai vide", dict(bon, veille="")),
               ("correction +21 dB", dict(bon, correction_radio=21)),
               ("correction -21 dB", dict(bon, correction_radio=-21)),
               ("correction en texte", dict(bon, correction_radio="fort")),
               ("lien ftp", dict(bon, boutons={"2": {"nom": "X", "url": "ftp://a/b"}})),
               ("lien sans hôte", dict(bon, boutons={"2": {"nom": "X", "url": "http://"}})),
               ("lien avec espace", dict(bon, boutons={"2": {"nom": "X", "url": "http://a/b c"}})),
               ("lien sans nom", dict(bon, boutons={"2": {"nom": "", "url": "http://a/b"}})),
               ("nom sans lien", dict(bon, boutons={"2": {"nom": "X", "url": ""}})),
               ("nom trop long", dict(bon, boutons={"2": {"nom": "x" * 33, "url": "http://a/b"}})),
               ("nom avec retour à la ligne", dict(bon, boutons={"2": {"nom": "a\nb", "url": "http://a/b"}})),
               ("pas un objet", [1, 2])]:
    verif(f"refusé : {nom}", g.valider(d)[1])
verif("sans fichier : valeurs par défaut (15 min, correction 0 dB)", g.lire_reglages() == g.defaut() and g.defaut()["correction_radio"] == 0)
r_anc, err_anc = g.valider({"veille": 15, "volume_radio": 50, "boutons": {}})
verif("ancien fichier avec volume_radio : lisible, correction 0, volume_radio retiré", r_anc is None or ("volume_radio" not in r_anc and r_anc["correction_radio"] == 0))
verif("correction -3 dB gardée", g.valider(bon)[0]["correction_radio"] == -3)
aac = dict(bon, boutons={"2": {"nom": "France Inter", "url": "http://icecast.radiofrance.fr/franceinter-hifi.aac"}})
r_aac, err = g.valider(aac)
verif("lien .aac : accepté par la validation commune (fichier existant lisible)", not err)
verif("lien .aac : refusé par la page (D-20)", g.formats_refuses(r_aac))
verif("lien .m3u8 : refusé par la page", g.formats_refuses(g.valider(dict(bon, boutons={"2": {"nom": "X", "url": "https://a/b/live.M3U8?x=1"}}))[0]))
verif("liens .mp3 et sans extension : acceptés par la page", not g.formats_refuses(r))

# --- Page web : vrai serveur sur 127.0.0.1 ---
serveur = g.creer_serveur("127.0.0.1", 0)
threading.Thread(target=serveur.serve_forever, daemon=True).start()
racine_url = f"http://127.0.0.1:{serveur.server_address[1]}/"
base = racine_url + "reglages"
class SansRedirection(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k): return None
ouvreur = urllib.request.build_opener(SansRedirection)
def requete(donnees=None, entetes=None):
    req = urllib.request.Request(base, data=donnees, headers=entetes or {})
    try:
        rep = ouvreur.open(req, timeout=5); return rep.status, rep.read().decode("utf-8")
    except urllib.error.HTTPError as ex:
        return ex.code, ex.read().decode("utf-8")
def formulaire(**k):
    champs = {"veille": "20", "correction": "-3", "nom2": "France Inter",
              "url2": "https://icecast.radiofrance.fr/franceinter-midfi.mp3",
              "nom3": "", "url3": "", "nom4": "FIP", "url4": "http://exemple.test/fip"}
    champs.update(k); return urllib.parse.urlencode(champs).encode()
code, corps = requete()
verif("GET / : page affichée avec 15 min par défaut", code == 200 and 'name="veille"' in corps and 'value="15"' in corps)
verif("page : trois boutons BP2 à BP4", all(f"Bouton BP{n}" in corps for n in "234") and "BP5" not in corps)
code, _ = requete(formulaire(veille="3"))
verif("POST délai 3 min : refusé (400), aucune demande déposée", code == 400 and not os.path.exists(os.environ["REGLAGES_DEMANDE"]))
code, corps = requete(formulaire(nom2="<script>", url2="javascript:alert(1)"))
verif("POST lien javascript: refusé, texte saisi échappé", code == 400 and 'value="<script>"' not in corps and 'value="&lt;script&gt;"' in corps)
code, corps = requete(formulaire(url2="http://icecast.radiofrance.fr/franceinter-hifi.aac"))
verif("POST lien .aac : refusé (400), message MP3, rien déposé", code == 400 and "MP3" in corps and not os.path.exists(os.environ["REGLAGES_DEMANDE"]))
def tester(url, entete=True):
    req = urllib.request.Request(racine_url + "tester?url=" + urllib.parse.quote(url, safe=""),
                                 headers={"X-SpotySalon": "1"} if entete else {})
    try:
        rep = ouvreur.open(req, timeout=20); return rep.status, json.loads(rep.read().decode("utf-8"))
    except urllib.error.HTTPError as ex:
        return ex.code, json.loads(ex.read().decode("utf-8"))
code, r_ = tester("http://ok/inter.mp3")
verif("/tester lien MP3 : lisible, en-tête affiché", code == 200 and r_["ok"] and "MPEG 1.0 L III" in r_["texte"])
code, r_ = tester("http://ko/panne.mp3")
verif("/tester lien en panne : illisible, message de mpg123", code == 200 and not r_["ok"] and "Cannot open stream" in r_["texte"])
code, r_ = tester("http://icecast.radiofrance.fr/franceinter-hifi.aac")
verif("/tester lien .aac : refusé sans décodage (MP3 seulement)", not r_["ok"] and "MP3" in r_["texte"])
code, r_ = tester("javascript:alert(1)")
verif("/tester lien javascript: refusé", not r_["ok"] and "http://" in r_["texte"])
code, r_ = tester("http://ok/inter.mp3", entete=False)
verif("/tester sans l'en-tête de la page (autre site) : refusé (403)", code == 403 and not r_["ok"])
import threading as _th, time as _t
g.TEST_S = 2
f_ = _th.Thread(target=lambda: tester("http://lent/a.mp3")); f_.start(); _t.sleep(0.3)
deb = _t.monotonic(); code, _ = requete(); duree = _t.monotonic() - deb
verif("page servie pendant un test de 2 s en cours (serveur multitâche)", code == 200 and duree < 1.0)
f_.join(); g.TEST_S = 12
code, corps = requete(formulaire(url3="http://ko/panne.mp3", nom3="Panne"))
verif("Enregistrer avec un lien illisible : refusé (400), rien déposé, ✗ sous le lien", code == 400 and "BP3 : illisible" in corps
      and 'class="test ko" id="t3"' in corps and not os.path.exists(os.environ["REGLAGES_DEMANDE"]))
g._cache.clear(); g.TEST_S = 1
code, corps = requete(formulaire(url3="http://lent/flux.mp3", nom3="Lent"))
verif("lien sans réponse : refusé au bout du délai", code == 400 and "aucun son" in corps)
g.TEST_S = 12
verif("page : « Écouter ici », zones de résultat, test automatique, plus de bouton « Tester »",
      corps.count("Écouter ici</button>") == 3 and "<audio" in corps and 'id="t2"' in corps and 'id="t4"' in corps
      and "/tester?url=" in corps and 'value="tester"' not in corps)
code, _ = requete(formulaire(), {"Origin": "http://autre-site.test"})
verif("POST depuis une autre origine : refusé (403)", code == 403 and not os.path.exists(os.environ["REGLAGES_DEMANDE"]))
code, _ = requete(b"x" * (g.TAILLE_MAX + 1))
verif("POST trop grand : refusé (413)", code == 413)
code, _ = requete(formulaire(), {"Origin": racine_url.rstrip("/")})
verif("POST valide : redirection (303) et demande déposée", code == 303 and os.path.exists(os.environ["REGLAGES_DEMANDE"]))
code, corps = requete()
verif("page juste après : « Enregistrement en cours »", "Enregistrement en cours" in corps)

# --- Page d'accueil (T38) ---
def appel(chemin, donnees=None, entete=True, origine=None):
    h = {"X-SpotySalon": "1"} if entete else {}
    if origine: h["Origin"] = origine
    req = urllib.request.Request(racine_url + chemin, data=donnees, headers=h)
    try:
        rep = ouvreur.open(req, timeout=10); corps = rep.read().decode("utf-8"); code = rep.status
    except urllib.error.HTTPError as ex:
        corps = ex.read().decode("utf-8"); code = ex.code
    try:
        return code, json.loads(corps)
    except ValueError:
        return code, corps
import time as _tm
maint = int(_tm.time())
def ecrire(nom, texte): open(tmp + "/" + nom, "w", encoding="utf-8").write(texte)
code, corps = appel("")
verif("GET / : page d'accueil, lien vers /reglages, volume, BP2 à BP4, rien d'inséré en HTML",
      code == 200 and 'href="/reglages"' in corps and 'id="volume"' in corps
      and all(f'id="b{n}"' in corps for n in "234") and "France Inter" not in corps and "/etat" in corps)
verif("accueil : « Arrêter la radio » caché par défaut", 'id="arret" onclick="appui(\'arret\')" hidden' in corps)
code, corps = requete()
verif("GET /reglages : page de réglage", code == 200 and 'name="veille"' in corps and 'href="/"' in corps)
code, _ = appel("etat", entete=False)
verif("/etat sans l'en-tête de la page : refusé (403)", code == 403)
code, r_ = appel("etat")
verif("/etat sans aucun état : rien en cours, volume 127 (0 dB)", code == 200 and r_["source"] == "rien"
      and r_["volume"] == {"valeur": 127, "db": 0})
ecrire("rl/meta.env", f"TITLE=Titre é\nARTIST=Artiste\nALBUM=Album\nDURATION_MS=200000\nPOSITION_MS=10000\n"
       f"STATE=playing\nUPDATED_TS={maint - 5}\nVOLUME=40000\nLIBRESPOT_PID=\n"
       f"COVER_URL=https://i.scdn.co/image/ab67616d0000b273ccc\n")
code, r_ = appel("etat")
verif("/etat Spotify en lecture : titre, pochette, position estimée (environ 15 s)",
      r_["source"] == "spotify" and r_["spotify"]["titre"] == "Titre é"
      and r_["spotify"]["pochette"].endswith("b273ccc") and 14000 <= r_["spotify"]["position_ms"] <= 17000)
ecrire("rl/meta.env", 'STATE=paused\nTITLE=<b>x</b>\nPOSITION_MS=900000\nDURATION_MS=200000\n'
       'COVER_URL=https://x.test/a"><script>\nLIBRESPOT_PID=\n')
code, r_ = appel("etat")
verif("/etat Spotify en pause : position bornée à la durée, pochette piégée retirée",
      r_["source"] == "spotify" and r_["spotify"]["etat"] == "paused" and r_["spotify"]["position_ms"] == 200000
      and r_["spotify"]["pochette"] == "")
ecrire("rl/meta.env", "STATE=playing\nLIBRESPOT_PID=999999\n")
code, r_ = appel("etat")
verif("/etat librespot disparu : rien en cours", r_["source"] == "rien" and r_["spotify"]["etat"] == "stopped")
ecrire("radio/etat", f"ETAT=lecture\nBOUTON=3\nSTATION=FIP\nTITRE=Artiste - Morceau\nUPDATED_TS={maint}\n")
ecrire("sps/etat", "ETAT=marche\n")
code, r_ = appel("etat")
verif("/etat radio en cours : prioritaire, station, titre, bouton 3, état de la façade",
      r_["source"] == "radio" and r_["radio"]["station"] == "FIP" and r_["radio"]["bouton"] == "3"
      and r_["radio"]["titre"] == "Artiste - Morceau" and r_["facade"] == "marche")
ecrire("radio/etat", f"ETAT=lecture\nBOUTON=3\nSTATION=FIP\nUPDATED_TS={maint - 60}\n")
code, r_ = appel("etat")
verif("/etat état de la radio périmé (service arrêté) : ignoré", r_["source"] == "rien" and r_["radio"]["bouton"] == "")
code, r_ = appel("volume", b"valeur=100", entete=False)
verif("/volume sans l'en-tête : refusé (403), volume inchangé", code == 403 and not os.path.exists(tmp + "/dac"))
code, r_ = appel("volume", b"valeur=100", origine="http://autre-site.test")
verif("/volume depuis une autre origine : refusé (403)", code == 403 and not os.path.exists(tmp + "/dac"))
for v in (b"valeur=128", b"valeur=-1", b"valeur=fort", b""):
    code, _ = appel("volume", v)
    verif(f"/volume {v.decode() or '(vide)'} : refusé (400)", code == 400 and not os.path.exists(tmp + "/dac"))
code, r_ = appel("volume", b"valeur=100&fin=1")
verif("/volume 100 : réglé, relu (-27 dB)", code == 200 and r_["volume"] == {"valeur": 100, "db": -27}
      and open(tmp + "/dac").read() == "100")
code, r_ = appel("etat")
verif("/etat juste après : volume relu à 100 (cache vidé)", r_["volume"]["valeur"] == 100)
code, r_ = appel("volume", b"valeur=0")
verif("/volume 0 accepté (bornes)", code == 200 and r_["volume"]["valeur"] == 0)
ecrire("dac.panne", "")
code, r_ = appel("volume", b"valeur=50")
verif("/volume amixer en échec : erreur 500 avec message", code == 500 and "DAC" in r_["texte"])
_tm.sleep(g.VOLUME_CACHE_S + 0.1)
code, r_ = appel("etat")
verif("/etat volume illisible : null (curseur désactivé)", r_["volume"] is None)
os.remove(tmp + "/dac.panne")
code, _ = appel("bouton", b"n=2", entete=False)
verif("/bouton sans l'en-tête : refusé (403), rien déposé", code == 403 and not os.path.exists(os.environ["REGLAGES_APPUI"]))
for v in (b"n=5", b"n=1", b"n=", b"n=2%0AAPPUI=3"):
    code, _ = appel("bouton", v)
    verif(f"/bouton {v.decode()} : refusé (400)", code == 400 and not os.path.exists(os.environ["REGLAGES_APPUI"]))
code, r_ = appel("bouton", b"n=3")
a1 = open(os.environ["REGLAGES_APPUI"], encoding="utf-8").read()
verif("/bouton 3 : appui déposé pour facade (APPUI, ID, UPDATED_TS)", code == 200 and "APPUI=3\n" in a1
      and "ID=" in a1 and "UPDATED_TS=" in a1 and "BP3" in r_["texte"])
code, r_ = appel("bouton", b"n=arret")
a2 = open(os.environ["REGLAGES_APPUI"], encoding="utf-8").read()
verif("/bouton arret : déposé, nouvel identifiant", code == 200 and "APPUI=arret\n" in a2
      and a1.split("ID=")[1].split()[0] != a2.split("ID=")[1].split()[0])
os.remove(os.environ["REGLAGES_APPUI"])
# D-30 : volume de départ
verif("volume de départ : 97 (−30 dB)", g.VOLUME_DEPART == 97)
ecrire("dac", "127")
verif("départ sans lecture : réglé à 97", g.volume_depart(2, 0) == "réglé" and open(tmp + "/dac").read() == "97")
ecrire("dac", "120"); ecrire("rl/meta.env", "STATE=playing\nLIBRESPOT_PID=\n")
verif("départ, Spotify en lecture : laissé à 120", g.volume_depart(2, 0) == "laissé" and open(tmp + "/dac").read() == "120")
ecrire("rl/meta.env", "STATE=paused\nLIBRESPOT_PID=\n")
verif("départ, Spotify en pause : laissé", g.volume_depart(2, 0) == "laissé" and open(tmp + "/dac").read() == "120")
ecrire("rl/meta.env", "STATE=stopped\n")
ecrire("radio/etat", f"ETAT=connexion\nBOUTON=2\nSTATION=X\nUPDATED_TS={int(_tm.time())}\n")
verif("départ, radio en connexion : laissé", g.volume_depart(2, 0) == "laissé" and open(tmp + "/dac").read() == "120")
os.remove(tmp + "/radio/etat"); ecrire("dac.panne", "")
verif("départ, DAC absent : échec après les essais, sans exception", g.volume_depart(3, 0) == "échec")
os.remove(tmp + "/dac.panne")
for f_ in ("rl/meta.env", "radio/etat", "sps/etat", "dac"):
    if os.path.exists(tmp + "/" + f_): os.remove(tmp + "/" + f_)
code, corps = requete()

# --- Sauvegarde (rôle root), fausse couche réelle ---
verif("sauver : code 0", g.sauver() == 0)
couche = json.load(open(os.environ["REGLAGES_COUCHE_FICHIER"], encoding="utf-8"))
surcouche = json.load(open(os.environ["REGLAGES_FICHIER"], encoding="utf-8"))
verif("sauver : écrit sur la couche réelle et dans la surcouche", couche == surcouche and couche["veille"] == 20)
verif("sauver : aucun fichier temporaire laissé", not any(n.endswith(".tmp") for d in (tmp + "/couche/etc/spotysalon", tmp + "/surcouche/etc/spotysalon") for n in os.listdir(d)))
verif("résultat OK écrit", "RESULTAT=OK" in open(os.environ["REGLAGES_RESULTAT"], encoding="utf-8").read())
os.utime(os.environ["REGLAGES_RESULTAT"], None)
code, corps = requete()
verif("page : valeurs enregistrées et message OK", 'value="20"' in corps and "France Inter" in corps and 'class="ok"' in corps)
requete(formulaire(jamais="1"), {"Origin": racine_url.rstrip("/")}); g.sauver()
verif("« jamais » enregistré", g.lire_reglages()["veille"] == "jamais")
code, corps = requete()
verif("page : case « Jamais » cochée", 'name="jamais" value="1" checked' in corps)
# demande modifiée à la main (cnuma) : revérifiée par root
open(os.environ["REGLAGES_DEMANDE"], "w").write(json.dumps(dict(bon, veille=999)))
verif("sauver : demande invalide refusée, réglages inchangés", g.sauver() == 1 and g.lire_reglages()["veille"] == "jamais")
open(os.environ["REGLAGES_DEMANDE"], "w").write("{pas du json")
verif("sauver : demande illisible refusée", g.sauver() == 1 and "KO" in open(os.environ["REGLAGES_RESULTAT"], encoding="utf-8").read())
os.remove(os.environ["REGLAGES_DEMANDE"])
verif("sauver : pas de demande, rien à faire (code 0)", g.sauver() == 0)
# réglages enregistrés abîmés : la page revient aux valeurs par défaut
open(os.environ["REGLAGES_FICHIER"], "w").write("{abîmé")
verif("fichier de réglages abîmé : valeurs par défaut", g.lire_reglages() == g.defaut())
# refermeture impossible : signalée, rien n'est caché
g.refermer_couche = lambda: False
requete(formulaire(), {"Origin": racine_url.rstrip("/")})
verif("carte restée ouverte : code 1 et message « redémarrer »", g.sauver() == 1 and "redémarrer" in open(os.environ["REGLAGES_RESULTAT"], encoding="utf-8").read())
serveur.shutdown()
print("RESULTAT", "OK" if ok else "KO")
sys.exit(0 if ok else 1)
