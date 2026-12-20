#!/usr/bin/env python3
# -----------------------------------------------------------------------------
# Project   : SpotySalon - page d'accueil, page de réglage et enregistrement
#             sur la carte SD
# File      : /usr/local/bin/reglages.py
# Version   : v1.6  (2026-12-20)
# Signature : #cNumaProd
# Changelog : v1.0 page web http://raspotify.local (délai de veille, stations
#                  des boutons BP2 à BP4, volume de la radio) et copie des
#                  réglages sur la couche réelle de la carte (T18, D-15,
#                  D-16, D-19)
#           v1.1 la page refuse les liens que mpg123 ne lit pas (AAC, Ogg,
#                listes .m3u / .pls…), repérés par leur extension (T20,
#                D-20) ; un fichier déjà enregistré avec un tel lien reste
#                lisible (affiché pour être corrigé)
#           v1.2 liens testés par le mpg123 du boîtier (décodage de quelques
#                secondes, sans son) : bouton « Tester sur le boîtier » et à
#                chaque enregistrement, un lien illisible est refusé ; bouton
#                « Écouter ici » qui joue le flux dans le navigateur (T20,
#                D-21)
#           v1.3 texte d'aide : un appui pendant Spotify coupe le son de
#                Spotify (D-28)
#           v1.4 liens testés automatiquement (D-21, demande du 20 déc.) :
#                au chargement de la page et pendant la saisie, par
#                /tester (JSON, en-tête X-SpotySalon exigé) ; bouton
#                « Tester sur le boîtier » retiré ; serveur multitâche
#                (un test ne bloque pas la page), 3 tests à la fois au
#                plus, résultats gardés 60 s
#           v1.5 « Volume de la radio » remplacé par une correction du
#                niveau de la radio par rapport à Spotify, de −20 à +20 dB
#                (« correction_radio », D-29) ; « volume_radio » d'un
#                fichier existant ignoré
#           v1.6 page d'accueil sur / (T38, D-29) : en cours (Spotify avec
#                pochette, radio avec station et titre, sinon en attente)
#                rafraîchi toutes les 2 s par /etat ; volume général par le
#                réglage matériel du DAC 'D10s ' (0 à 127, /volume) ;
#                boutons BP2 à BP4 et « Arrêter la radio » (/bouton),
#                transmis à facade.py comme un appui réel ; réglages
#                déplacés sur /reglages (POST sur / encore accepté) ;
#                au démarrage du service, volume général mis à −30 dB
#                (le 50 % de Spotify) sauf si Spotify est déjà lancé (en
#                lecture ou en pause) ou une radio en cours (D-30)
# Usage     : reglages.py web      # reglages-web.service, utilisateur cnuma
#             reglages.py sauver   # reglages-sauver.service, root, lancé par
#                                  # reglages-sauver.path
# -----------------------------------------------------------------------------
# La page ne fait que déposer une demande en RAM (/run/reglages-web) ; seul
# « sauver » (root) écrit sur la carte, après avoir revérifié la demande. Les
# deux rôles partagent valider(). Bibliothèque standard seulement. Ne touche
# jamais à raspotify.service (P2). La page d'accueil ne fait que lire les
# fichiers d'état en RAM, régler le volume du DAC (groupe audio) et déposer
# les appuis dans /run/reglages-web/appui, lu par facade.py (G2).

import html, json, os, re, shlex, socket, subprocess, sys, threading, time, urllib.parse
from concurrent.futures import ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

# --- Réglages -----------------------------------------------------------------
REGLAGES   = os.environ.get("REGLAGES_FICHIER", "/etc/spotysalon/reglages.json")
DEMANDE    = os.environ.get("REGLAGES_DEMANDE", "/run/reglages-web/demande.json")
RESULTAT   = os.environ.get("REGLAGES_RESULTAT", "/run/reglages-sauver/resultat")
COUCHE     = os.environ.get("REGLAGES_COUCHE", "/media/root-ro")  # couche réelle (overlayroot)
COUCHE_FICHIER = os.environ.get("REGLAGES_COUCHE_FICHIER", COUCHE + "/etc/spotysalon/reglages.json")
SIMULATION = os.environ.get("REGLAGES_SIMULATION") == "1"  # PC : ni mount, ni cache
PORT       = int(os.environ.get("REGLAGES_PORT", "80"))
# T38 : page d'accueil
META       = os.environ.get("REGLAGES_META", "/run/librespot/meta.env")
RADIO_ETAT = os.environ.get("REGLAGES_RADIO", "/run/spotysalon-radio/etat")
FACADE_ETAT = os.environ.get("REGLAGES_FACADE", "/run/spotysalon/etat")
APPUI      = os.environ.get("REGLAGES_APPUI", "/run/reglages-web/appui")
AMIXER     = shlex.split(os.environ.get("REGLAGES_AMIXER", "amixer -c 1"))
REGLAGE_DAC = "D10s "                    # réglage matériel du DAC, 0 à 127 (00_CONTEXT.md)
VOLUME_MIN, VOLUME_MAX = 0, 127          # 1 dB par pas, 127 = 0 dB (relevé du 20 déc. 2026)
VOLUME_CACHE_S = 1.5
VOLUME_DEPART_DB = -30                   # D-30 : le 50 % de Spotify (courbe de 60 dB)
VOLUME_DEPART = VOLUME_MAX + VOLUME_DEPART_DB
DEPART_ESSAIS, DEPART_PAUSE_S = 30, 2.0  # DAC USB pas encore prêt au démarrage
RADIO_VIEUX_S = 15                       # radio.py réécrit son état toutes les 5 s

BOUTONS = ("2", "3", "4")                 # D-17 : BP2 à BP4
VEILLE_DEFAUT, VEILLE_MIN, VEILLE_MAX = 15, 5, 120   # D-14, D-19 (minutes)
CORRECTION_MIN, CORRECTION_MAX = -20, 20      # dB, D-29
NOM_MAX, URL_MAX, TAILLE_MAX = 32, 500, 8192
ESSAIS_REFERMER = 5
# D-21 : test d'un lien par le lecteur du boîtier, sans sortie audio (-t)
MPG123_TEST = shlex.split(os.environ.get("REGLAGES_MPG123", "mpg123 -v -t -n 40"))
TEST_S      = 12
TESTS_MAX   = 3                      # mpg123 de test lancés en même temps
CACHE_S     = 60                     # résultat d'un lien gardé 60 s
ENTETE_MP3  = re.compile(r"MPEG [12](?:\.[05])? L ?I{1,3}\b[^\r\n]*")
# D-20 : mpg123 ne lit que le MP3, et pas les listes de lecture
NON_LUS = (".aac", ".aacp", ".m4a", ".mp4", ".ogg", ".oga", ".opus", ".flac",
           ".m3u", ".m3u8", ".pls", ".asx", ".xspf")


def defaut():
    return {"version": 1, "veille": VEILLE_DEFAUT, "correction_radio": 0,
            "boutons": {n: {"nom": "", "url": ""} for n in BOUTONS}}


def entier(v):
    if isinstance(v, bool):
        return None
    try:
        return int(str(v).strip())
    except (TypeError, ValueError):
        return None


def texte_propre(s):
    return not any(ord(c) < 32 or ord(c) == 127 for c in s)


def lien_invalide(url):
    """Message d'erreur si le lien n'est pas acceptable, sinon None."""
    p = urllib.parse.urlsplit(url)
    if (len(url) > URL_MAX or p.scheme not in ("http", "https") or not p.netloc
            or not texte_propre(url) or any(c.isspace() for c in url)):
        return f"lien en http:// ou https://, sans espace, {URL_MAX} caractères au plus"
    return None


def valider(d):
    """(réglages normalisés, []) ou (None, liste d'erreurs en français)."""
    if not isinstance(d, dict):
        return None, ["format des réglages invalide"]
    err = []
    v = d.get("veille")
    if v == "jamais":
        veille = "jamais"
    else:
        veille = entier(v)
        if veille is None or not VEILLE_MIN <= veille <= VEILLE_MAX:
            err.append(f"délai de veille : de {VEILLE_MIN} à {VEILLE_MAX} minutes, ou « jamais »")
    correction = entier(d.get("correction_radio", 0))
    if correction is None or not CORRECTION_MIN <= correction <= CORRECTION_MAX:
        err.append(f"correction de la radio : de {CORRECTION_MIN} à +{CORRECTION_MAX} dB")
    boutons_in = d.get("boutons")
    if not isinstance(boutons_in, dict):
        boutons_in = {}
        err.append("stations des boutons absentes")
    boutons = {}
    for n in BOUTONS:
        b = boutons_in.get(n) or {}
        nom, url = b.get("nom", ""), b.get("url", "")
        if not isinstance(nom, str) or not isinstance(url, str):
            err.append(f"BP{n} : format invalide")
            continue
        nom, url = nom.strip(), url.strip()
        if len(nom) > NOM_MAX or not texte_propre(nom):
            err.append(f"BP{n} : nom de {NOM_MAX} caractères au plus, sans caractère de contrôle")
        if url and lien_invalide(url):
            err.append(f"BP{n} : {lien_invalide(url)}")
        if url and not nom:
            err.append(f"BP{n} : nom de la station manquant")
        if nom and not url:
            err.append(f"BP{n} : lien du flux manquant")
        boutons[n] = {"nom": nom, "url": url}
    if err:
        return None, err
    return {"version": 1, "veille": veille, "correction_radio": correction, "boutons": boutons}, []


def formats_refuses(r):
    """Erreurs pour les liens que le lecteur ne lira pas (page seulement)."""
    err = []
    for n in BOUTONS:
        chemin = urllib.parse.urlsplit(r["boutons"][n]["url"]).path.lower()
        if chemin.endswith(NON_LUS):
            err.append(f"BP{n} : la radio ne lit que le MP3 (lien direct du flux, "
                       f"par exemple …-midfi.mp3), pas « {chemin.rsplit('.', 1)[-1]} »")
    return err


def tester_lien(url):
    """(lisible, texte) : quelques secondes décodées par mpg123, sans son."""
    try:
        p = subprocess.run(MPG123_TEST + [url], capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=TEST_S)
    except FileNotFoundError:
        return False, "mpg123 absent du boîtier"
    except subprocess.TimeoutExpired:
        return False, f"aucun son décodé au bout de {TEST_S} s"
    sortie = p.stdout + "\n" + p.stderr
    entete = ENTETE_MP3.search(sortie)
    if p.returncode == 0 and entete:
        return True, f"lisible par le boîtier ({' '.join(entete.group(0).split())})"
    lignes = [l.strip() for l in re.split(r"[\r\n]+", sortie) if l.strip()]
    erreurs = [l for l in lignes if "rror" in l or "annot" in l]
    detail = (erreurs or lignes or ["sans message"])[-1]
    return False, f"illisible par le boîtier : {detail[:140]}"


_tests = threading.BoundedSemaphore(TESTS_MAX)
_cache, _cache_verrou = {}, threading.Lock()


def tester_lien_garde(url):
    """tester_lien, résultat gardé CACHE_S s, TESTS_MAX tests à la fois."""
    with _cache_verrou:
        c = _cache.get(url)
        if c and time.monotonic() - c[0] < CACHE_S:
            return c[1]
    if not _tests.acquire(timeout=TEST_S + 3):
        return False, "boîtier occupé par d'autres tests, réessayer"
    try:
        res = tester_lien(url)
    finally:
        _tests.release()
    with _cache_verrou:
        _cache[url] = (time.monotonic(), res)
    print(f"lien testé : {'lisible' if res[0] else 'illisible'} : {url}", flush=True)
    return res


def verifier_lien(url):
    """(lisible, texte) pour la page : forme, format MP3, puis décodage."""
    url = url.strip()
    if not url:
        return False, "lien vide"
    if lien_invalide(url):
        return False, lien_invalide(url)
    refus = formats_refuses({"boutons": {n: {"url": url if n == BOUTONS[0] else ""} for n in BOUTONS}})
    if refus:
        return False, refus[0].split(" : ", 1)[1]
    return tester_lien_garde(url)


def tester_liens(r):
    """{n: (lisible, texte)} pour chaque lien non vide, testés en parallèle."""
    liens = {n: r["boutons"][n]["url"] for n in BOUTONS if r["boutons"][n]["url"]}
    if not liens:
        return {}
    with ThreadPoolExecutor(max_workers=len(liens)) as ex:
        futurs = {n: ex.submit(tester_lien_garde, u) for n, u in liens.items()}
    return {n: f.result() for n, f in futurs.items()}


def lire_reglages():
    """Réglages enregistrés, ou valeurs par défaut si absents ou invalides."""
    try:
        with open(REGLAGES, encoding="utf-8") as f:
            r, err = valider(json.load(f))
        if not err:
            return r
    except (OSError, ValueError):
        pass
    return defaut()


def en_json(r):
    return json.dumps(r, ensure_ascii=False, indent=2) + "\n"


def ecrire_atomique(chemin, texte, mode=0o644):
    """Fichier temporaire, fsync, renommage, fsync du dossier."""
    dossier = os.path.dirname(chemin)
    os.makedirs(dossier, mode=0o755, exist_ok=True)
    tmp = f"{chemin}.tmp"
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC | getattr(os, "O_NOFOLLOW", 0), mode)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(texte)
        f.flush()
        os.fsync(f.fileno())
    os.chmod(tmp, mode)
    os.replace(tmp, chemin)
    if hasattr(os, "O_DIRECTORY"):
        dfd = os.open(dossier, os.O_RDONLY | os.O_DIRECTORY)
        try:
            os.fsync(dfd)
        finally:
            os.close(dfd)


# --- Rôle « sauver » (root) ---------------------------------------------------

def options_montage(cible):
    """Options du montage de cible lues dans /proc/mounts, ou None."""
    try:
        with open("/proc/mounts", encoding="utf-8") as f:
            for ligne in f:
                champs = ligne.split()
                if len(champs) >= 4 and champs[1] == cible:
                    return champs[3].split(",")
    except OSError:
        pass
    return None


def racine_en_overlay():
    try:
        with open("/proc/mounts", encoding="utf-8") as f:
            return any(l.split()[1:3] == ["/", "overlay"] for l in f if len(l.split()) >= 3)
    except OSError:
        return False


def remonter(mode):
    if SIMULATION:
        return True
    r = subprocess.run(["mount", "-o", f"remount,{mode}", COUCHE],
                       capture_output=True, text=True)
    if r.returncode != 0:
        print(f"mount {mode} : {r.stderr.strip()}", flush=True)
    return r.returncode == 0


def refermer_couche():
    """Retour en lecture seule ; le cache est vidé d'abord (09_PIEGES.md)."""
    for essai in range(1, ESSAIS_REFERMER + 1):
        if not SIMULATION:
            os.sync()
            with open("/proc/sys/vm/drop_caches", "w") as f:
                f.write("2\n")
        if remonter("ro") and (SIMULATION or "ro" in (options_montage(COUCHE) or [])):
            return True
        time.sleep(1)
    return False


def ecrire_resultat(ok, message):
    ecrire_atomique(RESULTAT, f"RESULTAT={'OK' if ok else 'KO'}\nMESSAGE={message}\n"
                              f"UPDATED_TS={int(time.time())}\n")
    print(f"{'OK' if ok else 'KO'} : {message}", flush=True)


def lire_demande():
    """Lecture prudente d'un fichier déposé par cnuma : pas de lien, taille bornée."""
    fd = os.open(DEMANDE, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0))
    with os.fdopen(fd, "rb") as f:
        donnees = f.read(TAILLE_MAX + 1)
    if len(donnees) > TAILLE_MAX:
        raise ValueError("demande trop grande")
    return json.loads(donnees.decode("utf-8"))


def sauver():
    try:
        r, err = valider(lire_demande())
    except FileNotFoundError:
        return 0                            # rien à faire
    except (OSError, ValueError) as e:
        ecrire_resultat(False, f"demande illisible ({e})")
        return 1
    if err:
        ecrire_resultat(False, "demande refusée : " + " ; ".join(err))
        return 1
    texte = en_json(r)
    try:
        overlay = os.path.isdir(COUCHE) if SIMULATION else racine_en_overlay()
        if overlay:
            # D-16 : la copie en RAM seule serait perdue au redémarrage
            if not SIMULATION and options_montage(COUCHE) is None:
                ecrire_resultat(False, f"{COUCHE} non monté : rien n'est enregistré")
                return 1
            if not remonter("rw"):
                ecrire_resultat(False, "carte impossible à ouvrir en écriture : rien n'est enregistré")
                return 1
            try:
                ecrire_atomique(COUCHE_FICHIER, texte)
            finally:
                ferme = refermer_couche()
            if not ferme:
                ecrire_atomique(REGLAGES, texte)
                ecrire_resultat(False, "enregistré, mais la carte est restée ouverte en écriture : redémarrer le Pi")
                return 1
        ecrire_atomique(REGLAGES, texte)    # copie vue par / (surcouche en RAM, ou carte sans protection)
    except OSError as e:
        ecrire_resultat(False, f"écriture impossible ({e})")
        return 1
    veille = r["veille"] if r["veille"] == "jamais" else f"{r['veille']} min"
    ecrire_resultat(True, f"enregistré sur la carte (veille : {veille})")
    return 0


# --- Rôle « web » (cnuma) -----------------------------------------------------

def lire_cles(chemin):
    """Fichier CLE=valeur en RAM (meta.env, états) ; {} s'il manque."""
    d = {}
    try:
        with open(chemin, encoding="utf-8", errors="replace") as f:
            for ligne in f.read(16384).splitlines():
                if "=" in ligne:
                    k, v = ligne.split("=", 1)
                    d[k.strip()] = v.strip()
    except OSError:
        pass
    return d


def librespot_vivant(pid):
    if not pid.isdigit():
        return True                        # hook lancé hors librespot : pas de contrôle
    try:
        with open(f"/proc/{pid}/comm", encoding="utf-8") as f:
            return f.read().strip() == "librespot"
    except OSError:
        return False


def nombre(v):
    try:
        return max(0, int(v))
    except (TypeError, ValueError):
        return 0


_volume, _volume_verrou = [0.0, None], threading.Lock()


def lire_volume(frais=False):
    """Volume matériel du DAC (0 à 127), ou None si illisible ; gardé
    VOLUME_CACHE_S s (plusieurs pages ouvertes : un seul amixer)."""
    with _volume_verrou:
        if not frais and time.monotonic() - _volume[0] < VOLUME_CACHE_S:
            return _volume[1]
        try:
            p = subprocess.run(AMIXER + ["sget", REGLAGE_DAC], capture_output=True,
                               text=True, timeout=3)
            m = re.search(r"Playback (\d+) \[", p.stdout) if p.returncode == 0 else None
            valeur = int(m.group(1)) if m else None
        except (OSError, subprocess.TimeoutExpired):
            valeur = None
        _volume[0], _volume[1] = time.monotonic(), valeur
        return valeur


def regler_volume(valeur):
    """(vrai, volume relu) si amixer a accepté la valeur."""
    try:
        p = subprocess.run(AMIXER + ["-q", "sset", REGLAGE_DAC, str(valeur)],
                           capture_output=True, text=True, timeout=3)
        ok = p.returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        ok = False
    return ok, lire_volume(frais=True)


def etat_courant():
    """Ce que montre la page d'accueil (JSON de /etat)."""
    meta, radio, facade = lire_cles(META), lire_cles(RADIO_ETAT), lire_cles(FACADE_ETAT)
    try:
        radio_frais = time.time() - int(radio.get("UPDATED_TS", "0")) <= RADIO_VIEUX_S
    except ValueError:
        radio_frais = False
    radio_active = radio_frais and radio.get("ETAT") in ("connexion", "lecture")
    spotify_etat = meta.get("STATE", "")
    if not librespot_vivant(meta.get("LIBRESPOT_PID", "")):
        spotify_etat = "stopped"
    pochette = meta.get("COVER_URL", "")
    if not re.fullmatch(r"https://[A-Za-z0-9._~/%-]+", pochette):
        pochette = ""
    position = nombre(meta.get("POSITION_MS"))
    if spotify_etat == "playing":            # estimation, comme lcd-watcher
        position += max(0, int(time.time()) - nombre(meta.get("UPDATED_TS"))) * 1000
    duree = nombre(meta.get("DURATION_MS"))
    if duree:
        position = min(position, duree)
    if radio_active:
        source = "radio"
    elif spotify_etat in ("playing", "paused"):
        source = "spotify"
    else:
        source = "rien"
    volume = lire_volume()
    stations = lire_reglages()["boutons"]
    return {
        "source": source,
        "facade": facade.get("ETAT", ""),
        "spotify": {"etat": spotify_etat, "titre": meta.get("TITLE", ""),
                    "artiste": meta.get("ARTIST", ""), "album": meta.get("ALBUM", ""),
                    "pochette": pochette, "position_ms": position, "duree_ms": duree},
        "radio": {"etat": radio.get("ETAT", "") if radio_frais else "",
                  "bouton": radio.get("BOUTON", "") if radio_active else "",
                  "station": radio.get("STATION", ""), "titre": radio.get("TITRE", "")},
        "volume": None if volume is None else {"valeur": volume, "db": volume - VOLUME_MAX},
        "stations": {n: stations[n]["nom"] for n in BOUTONS},
    }


def volume_depart(essais=DEPART_ESSAIS, pause=DEPART_PAUSE_S):
    """D-30 : volume général de départ, au démarrage du service. Laissé tel
    quel si une lecture est lancée (pas de saut de son, par exemple pendant
    un déploiement). Rend « laissé », « réglé » ou « échec »."""
    for essai in range(essais):
        if etat_courant()["source"] != "rien":
            print(f"volume général laissé à {lire_volume(frais=True)} : lecture en cours", flush=True)
            return "laissé"
        ok, relu = regler_volume(VOLUME_DEPART)
        if ok:
            print(f"volume général de départ : {relu} ({VOLUME_DEPART_DB} dB)", flush=True)
            return "réglé"
        if essai + 1 < essais:
            time.sleep(pause)
    print(f"volume général de départ impossible à régler (DAC absent ?) après {essais} essais", flush=True)
    return "échec"


def deposer_appui(demande):
    """Appui demandé par la page, lu par facade.py (T38) ; écriture atomique
    en RAM, dans le dossier de reglages-web."""
    ecrire_atomique(APPUI, f"APPUI={demande}\nID={time.time_ns()}\n"
                           f"UPDATED_TS={int(time.time())}\n")


def lire_resultat():
    d = {}
    try:
        with open(RESULTAT, encoding="utf-8") as f:
            for ligne in f:
                if "=" in ligne:
                    k, v = ligne.rstrip("\n").split("=", 1)
                    d[k] = v
    except OSError:
        pass
    return d


def date_fichier(chemin):
    try:
        return os.stat(chemin).st_mtime
    except OSError:
        return 0.0


def e(s):
    return html.escape(str(s), quote=True)


STYLE = """body{font-family:system-ui,sans-serif;max-width:34rem;margin:1rem auto;padding:0 1rem;
color:#222;background:#fafafa}h1{font-size:1.4rem}fieldset{border:1px solid #ccc;border-radius:.5rem;
margin:0 0 1rem;padding:.6rem .9rem}legend{font-weight:600}label{display:block;margin:.4rem 0 .15rem}
input[type=text],input[type=url],input[type=number]{width:100%;box-sizing:border-box;padding:.45rem;
font-size:1rem}.ligne{display:flex;gap:1rem;align-items:center}.ligne label{margin:0}
button{font-size:1.05rem;padding:.6rem 1.4rem}.ok{color:#176b2c}.ko{color:#a11}.aide{color:#666;
font-size:.9rem}ul.ko{padding-left:1.2rem}button.petit{font-size:.9rem;padding:.3rem .8rem;
margin-top:.4rem}.test{font-size:.9rem;margin:.4rem 0 0}"""


SCRIPT = """function ecouter(n){var a=document.getElementById('a'+n),
b=document.getElementById('e'+n),u=document.getElementById('url'+n).value.trim();
if(!a.paused){a.pause();a.removeAttribute('src');a.load();b.textContent='Écouter ici';return;}
if(!u)return;a.src=u;b.textContent='Arrêter';a.play().catch(function(e){
b.textContent='Écouter ici';alert('Lecture impossible dans ce navigateur : '+e.message);});}
var minuteurs={};
function verifier(n){var u=document.getElementById('url'+n).value.trim(),
z=document.getElementById('t'+n);if(!u){z.className='test';z.textContent='';return;}
z.className='test';z.textContent='Test du lien par le boîtier…';
var x=new XMLHttpRequest();x.open('GET','/tester?url='+encodeURIComponent(u));
x.setRequestHeader('X-SpotySalon','1');x.timeout=25000;
x.onload=function(){if(document.getElementById('url'+n).value.trim()!==u)return;
try{var r=JSON.parse(x.responseText);z.className='test '+(r.ok?'ok':'ko');
z.textContent=(r.ok?'✓ ':'✗ ')+r.texte;}catch(e){z.className='test ko';
z.textContent='✗ réponse du boîtier illisible';}};
x.onerror=x.ontimeout=function(){z.className='test ko';z.textContent='✗ boîtier injoignable';};
x.send();}
function planifier(n){clearTimeout(minuteurs[n]);minuteurs[n]=setTimeout(function(){verifier(n);},800);}
window.addEventListener('load',function(){['2','3','4'].forEach(function(n){
var c=document.getElementById('url'+n);c.addEventListener('input',function(){planifier(n);});
if(!document.getElementById('t'+n).textContent)verifier(n);});});"""


STYLE_ACCUEIL = """body{font-family:system-ui,sans-serif;max-width:34rem;margin:1rem auto;padding:0 1rem;
color:#222;background:#fafafa}h1{font-size:1.4rem;display:flex;justify-content:space-between;
align-items:baseline}h1 a{font-size:.95rem;font-weight:400}.carte{border:1px solid #ccc;
border-radius:.5rem;padding:.8rem;margin:0 0 1rem;background:#fff}.encours{display:flex;gap:.9rem;
align-items:center}#pochette{width:7.5rem;height:7.5rem;object-fit:cover;border-radius:.3rem;
background:#ddd;flex:none}#source{color:#666;font-size:.85rem;text-transform:uppercase;
letter-spacing:.05em}#titre{font-size:1.15rem;font-weight:600;margin:.2rem 0;overflow-wrap:anywhere}
#artiste{overflow-wrap:anywhere}#detail{color:#666;font-size:.9rem;margin-top:.3rem}
.barre{height:.3rem;background:#e3e3e3;border-radius:.2rem;margin-top:.5rem}
.barre div{height:100%;width:0;background:#1db954;border-radius:.2rem}
input[type=range]{width:100%}.boutons{display:flex;gap:.5rem;flex-wrap:wrap}
.boutons button{flex:1 1 30%;font-size:1rem;padding:.8rem .4rem;border:1px solid #bbb;
border-radius:.4rem;background:#f2f2f2}.boutons button.actif{background:#1d6fd6;color:#fff;
border-color:#1d6fd6}#arret{margin-top:.6rem;width:100%;font-size:1rem;padding:.7rem}
.aide{color:#666;font-size:.9rem}.ko{color:#a11}[hidden]{display:none!important}"""


SCRIPT_ACCUEIL = """var envoiVolume=null,saisieVolume=0,dernier=null;
function req(m,u,corps,ok){var x=new XMLHttpRequest();x.open(m,u);
x.setRequestHeader('X-SpotySalon','1');x.timeout=8000;
if(corps)x.setRequestHeader('Content-Type','application/x-www-form-urlencoded');
x.onload=function(){var r=null;try{r=JSON.parse(x.responseText);}catch(e){}
if(x.status!==200||!r){erreur(r&&r.texte?r.texte:'réponse du boîtier illisible');return;}
erreur('');ok(r);};x.onerror=x.ontimeout=function(){erreur('boîtier injoignable');};
x.send(corps||null);}
function erreur(t){var z=document.getElementById('erreur');z.textContent=t;z.hidden=!t;}
function txt(id,t){document.getElementById(id).textContent=t||'';}
function mmss(ms){var s=Math.floor(ms/1000);return Math.floor(s/60)+':'+('0'+s%60).slice(-2);}
function afficher(r){dernier=r;var p=document.getElementById('pochette'),s=r.spotify,ra=r.radio,
b=document.getElementById('barre');b.hidden=true;p.hidden=true;txt('detail','');
if(r.source==='radio'){txt('source','Radio'+(ra.bouton?' · BP'+ra.bouton:''));
txt('titre',ra.station);txt('artiste',ra.titre||(ra.etat==='connexion'?'Connexion…':'En direct'));
if(s.etat==='playing')txt('detail','Spotify joue en silence');}
else if(r.source==='spotify'){txt('source','Spotify'+(s.etat==='paused'?' · en pause':''));
txt('titre',s.titre);txt('artiste',s.artiste);txt('detail',s.album);
if(s.pochette){if(p.getAttribute('src')!==s.pochette)p.src=s.pochette;p.hidden=false;}
if(s.duree_ms>0){b.hidden=false;document.getElementById('avance').style.width=
Math.min(100,100*s.position_ms/s.duree_ms)+'%';txt('detail',(s.album?s.album+' · ':'')+
mmss(s.position_ms)+' / '+mmss(s.duree_ms));}}
else{txt('source',r.facade==='veille'?'En veille':(r.facade==='attente'?'Démarrage':'En attente'));
txt('titre','Rien en cours');txt('artiste',r.facade==='attente'?'Le boîtier démarre, boutons inactifs':
'Lancer Spotify sur « SpotiPi - Salon » ou une radio ci-dessous');}
var v=r.volume,c=document.getElementById('volume');
if(v===null){c.disabled=true;txt('vtexte','illisible');}
else{c.disabled=false;if(!envoiVolume&&Date.now()-saisieVolume>3000){c.value=v.valeur;txt('vtexte',v.db+' dB');}}
['2','3','4'].forEach(function(n){var e=document.getElementById('b'+n),nom=r.stations[n];
e.textContent=nom||('BP'+n+' (vide)');e.disabled=!nom||r.facade==='attente';
e.className=(r.source==='radio'&&ra.bouton===n)?'actif':'';});
document.getElementById('arret').hidden=r.source!=='radio';}
function rafraichir(){req('GET','/etat',null,afficher);}
function volume(fin){var c=document.getElementById('volume');saisieVolume=Date.now();
txt('vtexte',(c.value-127)+' dB');if(envoiVolume&&!fin)return;clearTimeout(envoiVolume);
envoiVolume=setTimeout(function(){envoiVolume=null;},250);
req('POST','/volume','valeur='+c.value+(fin?'&fin=1':''),function(r){
if(r.volume&&Date.now()-saisieVolume>1000){c.value=r.volume.valeur;txt('vtexte',r.volume.db+' dB');}});}
function appui(n){req('POST','/bouton','n='+n,function(r){txt('message',r.texte);
setTimeout(rafraichir,700);setTimeout(rafraichir,2000);});}
window.addEventListener('load',function(){var c=document.getElementById('volume');
c.addEventListener('input',function(){volume(false);});c.addEventListener('change',function(){volume(true);});
rafraichir();setInterval(function(){if(!document.hidden)rafraichir();},2000);});"""


def page_accueil():
    """Page fixe ; le contenu arrive par /etat (JS), rien n'est inséré en HTML."""
    boutons = "".join(f'<button type="button" id="b{n}" onclick="appui(\'{n}\')">BP{n}</button>'
                      for n in BOUTONS)
    return f"""<!DOCTYPE html>
<html lang="fr"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="referrer" content="no-referrer">
<title>SpotySalon</title><style>{STYLE_ACCUEIL}</style><script>{SCRIPT_ACCUEIL}</script></head><body>
<h1>SpotySalon <a href="/reglages">Réglages</a></h1>
<p class="ko" id="erreur" hidden></p>
<div class="carte"><div class="encours">
<img id="pochette" alt="Pochette" hidden>
<div><div id="source">…</div><div id="titre">Chargement…</div><div id="artiste"></div>
<div id="detail"></div></div></div>
<div class="barre" id="barre" hidden><div id="avance"></div></div></div>
<div class="carte"><label for="volume"><b>Volume général</b> : <span id="vtexte">…</span></label>
<input type="range" id="volume" min="{VOLUME_MIN}" max="{VOLUME_MAX}" step="1" disabled>
<p class="aide">Volume du DAC, pour Spotify comme pour la radio ; 0 dB = maximum.</p></div>
<div class="carte"><b>Radios</b><div class="boutons">{boutons}</div>
<button type="button" id="arret" onclick="appui('arret')" hidden>Arrêter la radio</button>
<p class="aide" id="message">Comme les boutons de la face avant : un appui lance la station
et réveille le boîtier, un second l'arrête.</p></div>
</body></html>"""


def page(r, erreurs=(), etat="", resultats=None):
    resultats = resultats or {}
    jamais = r["veille"] == "jamais"
    minutes = VEILLE_DEFAUT if jamais else r["veille"]
    stations = ""
    for n in BOUTONS:
        b = r["boutons"].get(n, {"nom": "", "url": ""})
        stations += f"""<fieldset><legend>Bouton BP{n}</legend>
<label for="nom{n}">Nom de la station</label>
<input type="text" id="nom{n}" name="nom{n}" maxlength="{NOM_MAX}" value="{e(b['nom'])}">
<label for="url{n}">Lien du flux</label>
<input type="url" id="url{n}" name="url{n}" maxlength="{URL_MAX}" placeholder="http://…mp3" value="{e(b['url'])}">
<div class="ligne"><button type="button" class="petit" id="e{n}" onclick="ecouter('{n}')">Écouter ici</button>
<audio id="a{n}" preload="none"></audio></div>{resultat_html(n, resultats.get(n))}
</fieldset>"""
    liste = "".join(f"<li>{e(x)}</li>" for x in erreurs)
    bloc_err = f'<ul class="ko">{liste}</ul>' if erreurs else ""
    rafraichir = '<meta http-equiv="refresh" content="2;url=/reglages">' if etat == "en cours" else ""
    return f"""<!DOCTYPE html>
<html lang="fr"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">{rafraichir}
<title>SpotySalon : réglages</title><style>{STYLE}</style><script>{SCRIPT}</script></head><body>
<p><a href="/">← Accueil</a></p>
<h1>SpotySalon : réglages</h1>
{etat_html(etat)}{bloc_err}
<form method="post" action="/reglages">
<fieldset><legend>Retour en veille</legend>
<label for="veille">Sans lecture depuis (minutes, de {VEILLE_MIN} à {VEILLE_MAX})</label>
<input type="number" id="veille" name="veille" min="{VEILLE_MIN}" max="{VEILLE_MAX}" value="{e(minutes)}">
<div class="ligne"><input type="checkbox" id="jamais" name="jamais" value="1"{" checked" if jamais else ""}>
<label for="jamais">Jamais (seul le bouton M/A met en veille)</label></div>
</fieldset>
{stations}
<fieldset><legend>Radio</legend>
<label for="correction">Correction du niveau de la radio par rapport à Spotify (dB, de {CORRECTION_MIN} à +{CORRECTION_MAX})</label>
<input type="number" id="correction" name="correction" min="{CORRECTION_MIN}" max="{CORRECTION_MAX}" step="1" value="{e(r['correction_radio'])}">
<p class="aide">La radio prend le niveau réglé sur Spotify (curseur de volume du téléphone, qui
règle aussi la radio en cours). Corriger ici si elle paraît plus forte (valeur négative)
ou plus faible (valeur positive) que Spotify ; 6 dB, c'est environ deux fois plus ou
moins fort.</p>
</fieldset>
<button type="submit">Enregistrer</button>
<p class="aide">Chaque lien est testé par le lecteur du boîtier dès qu'il est saisi
(quelques secondes décodées, sans son) : ✓ lisible, ✗ illisible ; un lien illisible
n'est pas enregistré. « Écouter ici » joue le flux sur cet appareil (un navigateur lit
aussi des formats que le boîtier refuse).</p>
</form>
<p class="aide">Liens de flux : MP3 seulement, lien direct (par exemple sur
fluxradios.com, ou http://icecast.radiofrance.fr/franceinter-midfi.mp3).
Un appui sur le bouton lance la station, un second l'arrête ; pendant une
lecture Spotify, la radio prend la main et Spotify est rendu muet, jusqu'à
l'arrêt de la radio ou une relance de Spotify depuis le téléphone. Les réglages sont écrits
sur la carte SD à chaque enregistrement.</p>
</body></html>"""


def resultat_html(n, res):
    """Zone du résultat de test du lien de BPn, remplie par la page (JS)."""
    if not res:
        return f'<p class="test" id="t{n}"></p>'
    lisible, texte = res
    return f'<p class="test {"ok" if lisible else "ko"}" id="t{n}">{"✓" if lisible else "✗"} {e(texte)}</p>'


def etat_html(etat):
    if not etat or etat == "aucun":
        return ""
    if etat == "en cours":
        return '<p>Enregistrement en cours…</p>'
    res = lire_resultat()
    classe = "ok" if res.get("RESULTAT") == "OK" else "ko"
    quand = time.strftime("%d/%m %H:%M", time.localtime(int(res.get("UPDATED_TS", "0") or 0)))
    return f'<p class="{classe}">Dernier enregistrement ({quand}) : {e(res.get("MESSAGE", ""))}</p>'


def etat_enregistrement():
    d, r = date_fichier(DEMANDE), date_fichier(RESULTAT)
    if not d and not r:
        return "aucun"
    if d > r and time.time() - d < 30:
        return "en cours"
    return "fait"


def depuis_formulaire(corps):
    q = urllib.parse.parse_qs(corps, keep_blank_values=True)
    g = lambda k: q.get(k, [""])[0]
    return {"veille": "jamais" if g("jamais") == "1" else g("veille"),
            "correction_radio": g("correction"),
            "boutons": {n: {"nom": g(f"nom{n}"), "url": g(f"url{n}")} for n in BOUTONS}}


class Page(BaseHTTPRequestHandler):
    server_version = "SpotySalon"
    sys_version = ""

    def envoyer(self, code, corps, entetes=()):
        donnees = corps.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(donnees)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Frame-Options", "DENY")
        for k, v in entetes:
            self.send_header(k, v)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(donnees)

    def envoyer_json(self, code, d):
        donnees = json.dumps(d, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(donnees)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(donnees)

    def do_GET(self):
        parties = urllib.parse.urlsplit(self.path)
        if parties.path == "/tester" and self.command == "GET":
            # En-tête propre à la page : une autre page web ne peut pas
            # l'ajouter sans autorisation (CORS), donc ne peut pas faire
            # lire un lien par le boîtier (R10)
            if self.headers.get("X-SpotySalon") != "1":
                return self.envoyer_json(403, {"ok": False, "texte": "demande refusée"})
            url = urllib.parse.parse_qs(parties.query).get("url", [""])[0]
            lisible, texte = verifier_lien(url)
            return self.envoyer_json(200, {"ok": lisible, "texte": texte})
        if parties.path == "/etat" and self.command == "GET":
            if self.headers.get("X-SpotySalon") != "1":      # R10, comme /tester
                return self.envoyer_json(403, {"texte": "demande refusée"})
            return self.envoyer_json(200, etat_courant())
        if parties.path == "/":
            return self.envoyer(200, page_accueil())
        if parties.path != "/reglages":
            return self.envoyer(404, "<p>Page inconnue</p>")
        self.envoyer(200, page(lire_reglages(), etat=etat_enregistrement()))

    do_HEAD = do_GET

    def do_POST(self):
        chemin = urllib.parse.urlsplit(self.path).path
        if chemin not in ("/", "/reglages", "/volume", "/bouton"):
            return self.envoyer(404, "<p>Page inconnue</p>")
        # Envoi depuis une autre page web (navigateur de la maison) : refusé
        origine = self.headers.get("Origin")
        if origine and urllib.parse.urlsplit(origine).netloc != self.headers.get("Host", ""):
            return self.envoyer(403, "<p>Origine refusée</p>")
        try:
            taille = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            taille = -1
        if not 0 <= taille <= TAILLE_MAX:
            return self.envoyer(413, "<p>Demande trop grande</p>")
        corps = self.rfile.read(taille).decode("utf-8", errors="replace")
        if chemin in ("/volume", "/bouton"):
            return self.action_accueil(chemin, corps)
        saisie = depuis_formulaire(corps)
        r, err = valider(saisie)
        if not err:
            err = formats_refuses(r)
        resultats = {}
        if not err:
            # D-21 : chaque lien est décodé par le lecteur du boîtier
            resultats = tester_liens(r)
            print(f"liens testés : { {n: ok for n, (ok, _) in resultats.items()} }", flush=True)
            err = [f"BP{n} : {t}" for n, (ok, t) in sorted(resultats.items()) if not ok]
        if err:
            affiche = lire_reglages()
            affiche["veille"] = saisie["veille"] if saisie["veille"] == "jamais" else (entier(saisie["veille"]) or VEILLE_DEFAUT)
            affiche["correction_radio"] = saisie["correction_radio"]
            affiche["boutons"] = saisie["boutons"]
            return self.envoyer(400, page(affiche, erreurs=err, resultats=resultats))
        try:
            ecrire_atomique(DEMANDE, en_json(r))
        except OSError as ex:
            return self.envoyer(500, page(r, erreurs=[f"demande impossible à déposer ({ex})"]))
        print(f"demande déposée par {self.client_address[0]}", flush=True)
        self.send_response(303)
        self.send_header("Location", "/reglages")
        self.send_header("Content-Length", "0")
        self.end_headers()

    def action_accueil(self, chemin, corps):
        """/volume et /bouton de la page d'accueil (T38) : en-tête de la page
        exigé, comme /tester (une autre page web ne peut pas l'ajouter)."""
        if self.headers.get("X-SpotySalon") != "1":
            return self.envoyer_json(403, {"texte": "demande refusée"})
        q = urllib.parse.parse_qs(corps, keep_blank_values=True)
        if chemin == "/volume":
            valeur = entier(q.get("valeur", [""])[0])
            if valeur is None or not VOLUME_MIN <= valeur <= VOLUME_MAX:
                return self.envoyer_json(400, {"texte": f"volume de {VOLUME_MIN} à {VOLUME_MAX}"})
            ok, relu = regler_volume(valeur)
            if not ok:
                return self.envoyer_json(500, {"texte": "volume du DAC impossible à régler"})
            if q.get("fin", [""])[0] == "1":
                print(f"volume général : {relu} ({(relu or 0) - VOLUME_MAX} dB), "
                      f"par {self.client_address[0]}", flush=True)
            return self.envoyer_json(200, {"volume": None if relu is None else
                                           {"valeur": relu, "db": relu - VOLUME_MAX}})
        demande = q.get("n", [""])[0]
        if demande not in BOUTONS + ("arret",):
            return self.envoyer_json(400, {"texte": "bouton inconnu"})
        try:
            deposer_appui(demande)
        except OSError as ex:
            return self.envoyer_json(500, {"texte": f"appui impossible à transmettre ({ex})"})
        print(f"appui demandé : {demande}, par {self.client_address[0]}", flush=True)
        texte = "Arrêt de la radio demandé" if demande == "arret" else f"Appui sur BP{demande} transmis"
        return self.envoyer_json(200, {"texte": texte})

    def log_message(self, fmt, *args):
        if self.command == "POST" or not str(args[1] if len(args) > 1 else "").startswith("2"):
            print(f"{self.client_address[0]} {fmt % args}", flush=True)


class Serveur(ThreadingHTTPServer):
    """IPv6 et IPv4 sur le même port : raspotify.local répond en IPv6 au PC."""
    address_family = socket.AF_INET6

    def server_bind(self):
        try:
            self.socket.setsockopt(socket.IPPROTO_IPV6, socket.IPV6_V6ONLY, 0)
        except (AttributeError, OSError):
            pass
        super().server_bind()


def creer_serveur(hote="::", port=PORT):
    if ":" in hote:
        return Serveur((hote, port), Page)
    return ThreadingHTTPServer((hote, port), Page)


def web():
    os.umask(0o022)
    try:
        serveur = creer_serveur()
    except OSError:                         # pas d'IPv6 : IPv4 seul
        serveur = creer_serveur("0.0.0.0")
    print(f"page de réglage sur le port {serveur.server_address[1]}", flush=True)
    threading.Thread(target=volume_depart, daemon=True).start()   # D-30
    serveur.serve_forever()


def main(argv):
    os.umask(0o022)
    if argv[1:] == ["web"]:
        return web()
    if argv[1:] == ["sauver"]:
        return sauver()
    print("usage : reglages.py web | sauver", file=sys.stderr)
    return 2


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv))
    except KeyboardInterrupt:
        pass
