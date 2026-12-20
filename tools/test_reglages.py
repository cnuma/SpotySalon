#!/usr/bin/env python3
# -----------------------------------------------------------------------------
# Projet    : SpotySalon
# Fichier   : tools/test_reglages.py (lancé sur le PC, jamais installé)
# Version   : v1.4  (2026-12-20)
# Signature : #cNumaProd
# Journal   : v1.0 contrôles, page web (vrai serveur sur 127.0.0.1) et
#             sauvegarde sur une fausse couche réelle (T18, D-15, D-16, D-19)
#             v1.1 liens non MP3 refusés par la page, lus s'ils sont déjà
#             enregistrés (T20, D-20)
#             v1.2 liens testés par un faux mpg123 : bouton « Tester sur le
#             boîtier », refus à l'enregistrement, « Écouter ici » (D-21)
#             v1.3 test automatique par /tester (en-tête exigé, multitâche)
#             v1.4 correction du niveau de la radio en dB (D-23)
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
})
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
base = f"http://127.0.0.1:{serveur.server_address[1]}/"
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
    req = urllib.request.Request(base + "tester?url=" + urllib.parse.quote(url, safe=""),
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
code, _ = requete(formulaire(), {"Origin": base.rstrip("/")})
verif("POST valide : redirection (303) et demande déposée", code == 303 and os.path.exists(os.environ["REGLAGES_DEMANDE"]))
code, corps = requete()
verif("page juste après : « Enregistrement en cours »", "Enregistrement en cours" in corps)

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
requete(formulaire(jamais="1"), {"Origin": base.rstrip("/")}); g.sauver()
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
requete(formulaire(), {"Origin": base.rstrip("/")})
verif("carte restée ouverte : code 1 et message « redémarrer »", g.sauver() == 1 and "redémarrer" in open(os.environ["REGLAGES_RESULTAT"], encoding="utf-8").read())
serveur.shutdown()
print("RESULTAT", "OK" if ok else "KO")
sys.exit(0 if ok else 1)
