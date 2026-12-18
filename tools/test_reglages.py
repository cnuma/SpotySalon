#!/usr/bin/env python3
# -----------------------------------------------------------------------------
# Projet    : SpotySalon
# Fichier   : tools/test_reglages.py (lancé sur le PC, jamais installé)
# Version   : v1.1  (2026-12-18)
# Signature : #cNumaProd
# Journal   : v1.0 contrôles, page web (vrai serveur sur 127.0.0.1) et
#             sauvegarde sur une fausse couche réelle (T18, D-15, D-16, D-19)
#             v1.1 liens non MP3 refusés par la page, lus s'ils sont déjà
#             enregistrés (T20, D-20)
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
spec = importlib.util.spec_from_file_location("reglages", racine + "/rootfs/usr/local/bin/reglages.py")
g = importlib.util.module_from_spec(spec); spec.loader.exec_module(g)
ok = True
def verif(nom, cond):
    global ok; ok &= bool(cond); print(("OK " if cond else "KO ") + nom)

# --- Contrôles des valeurs ---
bon = {"veille": 20, "volume_radio": 40, "boutons": {
    "2": {"nom": "France Inter", "url": "https://icecast.radiofrance.fr/franceinter-midfi.mp3"},
    "3": {"nom": "", "url": ""}, "4": {"nom": "FIP", "url": "http://exemple.test/fip"}}}
r, err = g.valider(bon)
verif("réglages valides acceptés", not err and r["veille"] == 20 and r["boutons"]["3"] == {"nom": "", "url": ""})
verif("« jamais » accepté", not g.valider(dict(bon, veille="jamais"))[1])
verif("délai donné en texte (formulaire) accepté", g.valider(dict(bon, veille="120"))[0]["veille"] == 120)
for nom, d in [("délai 4 min", dict(bon, veille=4)), ("délai 121 min", dict(bon, veille=121)),
               ("délai vrai/faux", dict(bon, veille=True)), ("délai vide", dict(bon, veille="")),
               ("volume 101", dict(bon, volume_radio=101)),
               ("lien ftp", dict(bon, boutons={"2": {"nom": "X", "url": "ftp://a/b"}})),
               ("lien sans hôte", dict(bon, boutons={"2": {"nom": "X", "url": "http://"}})),
               ("lien avec espace", dict(bon, boutons={"2": {"nom": "X", "url": "http://a/b c"}})),
               ("lien sans nom", dict(bon, boutons={"2": {"nom": "", "url": "http://a/b"}})),
               ("nom sans lien", dict(bon, boutons={"2": {"nom": "X", "url": ""}})),
               ("nom trop long", dict(bon, boutons={"2": {"nom": "x" * 33, "url": "http://a/b"}})),
               ("nom avec retour à la ligne", dict(bon, boutons={"2": {"nom": "a\nb", "url": "http://a/b"}})),
               ("pas un objet", [1, 2])]:
    verif(f"refusé : {nom}", g.valider(d)[1])
verif("sans fichier : valeurs par défaut (15 min, volume 50)", g.lire_reglages() == g.defaut())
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
    champs = {"veille": "20", "volume": "40", "nom2": "France Inter",
              "url2": "https://icecast.radiofrance.fr/franceinter-midfi.mp3",
              "nom3": "", "url3": "", "nom4": "FIP", "url4": "http://exemple.test/fip"}
    champs.update(k); return urllib.parse.urlencode(champs).encode()
code, corps = requete()
verif("GET / : page affichée avec 15 min par défaut", code == 200 and 'name="veille"' in corps and 'value="15"' in corps)
verif("page : trois boutons BP2 à BP4", all(f"Bouton BP{n}" in corps for n in "234") and "BP5" not in corps)
code, _ = requete(formulaire(veille="3"))
verif("POST délai 3 min : refusé (400), aucune demande déposée", code == 400 and not os.path.exists(os.environ["REGLAGES_DEMANDE"]))
code, corps = requete(formulaire(nom2="<script>", url2="javascript:alert(1)"))
verif("POST lien javascript: refusé, texte saisi échappé", code == 400 and "<script>" not in corps and "&lt;script&gt;" in corps)
code, corps = requete(formulaire(url2="http://icecast.radiofrance.fr/franceinter-hifi.aac"))
verif("POST lien .aac : refusé (400), message MP3, rien déposé", code == 400 and "MP3" in corps and not os.path.exists(os.environ["REGLAGES_DEMANDE"]))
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
