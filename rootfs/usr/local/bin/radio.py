#!/usr/bin/env python3
# -----------------------------------------------------------------------------
# Project   : SpotySalon - radios en direct lancées par BP2 à BP4
# File      : /usr/local/bin/radio.py
# Version   : v1.2  (2026-12-20)
# Signature : #cNumaProd
# Changelog : v1.0 lecteur mpg123 (mode commande -R) piloté par les appuis
#                  inscrits par facade.py dans /run/spotysalon/bouton (T20,
#                  D-17, D-18, D-20) : Spotify prioritaire (appui refusé
#                  pendant une lecture Spotify, radio arrêtée quand Spotify
#                  démarre ou reprend), appui sur la station en cours =
#                  arrêt, radio arrêtée au passage en veille ; volume et
#                  stations lus dans /etc/spotysalon/reglages.json ; état,
#                  station, titre ICY et messages écrits dans
#                  /run/spotysalon-radio/etat pour lcd-watcher et facade
#           v1.1 la dernière source demandée l'emporte (D-28) : un appui
#                pendant une lecture Spotify rend Spotify muet (réglage
#                « Spotify » d'asound.conf, amixer) et lance la radio ;
#                Spotify relancé du téléphone (passage à la lecture)
#                arrête la radio ; Spotify remis à 100 % dès qu'aucune
#                radio ne joue, au démarrage et toutes les 10 s ; radio
#                jouée sur le périphérique ALSA « radio » (sans le réglage
#                de Spotify)
#           v1.2 la radio prend le niveau de Spotify (D-29) : volume de
#                librespot (VOLUME du hook, courbe logarithmique sur 60 dB)
#                converti pour mpg123, suivi en direct (le curseur de volume
#                du téléphone règle aussi la radio), plus une correction en
#                dB réglée sur la page ; « volume_radio » n'est plus utilisé
# -----------------------------------------------------------------------------
# Ne possède ni GPIO ni écran (G2, P4) : il lit les fichiers de facade.py et
# du hook, et n'écrit que dans son propre dossier en RAM (G3). Ne touche
# jamais à raspotify.service (P2) : il ne fait que baisser ou remettre le
# réglage de volume ALSA de Spotify. Refuse de jouer si /etc/asound.conf n'a
# pas le mélangeur dmix et le périphérique « radio » : sans mélangeur, une
# lecture Spotify lancée pendant la radio ferait planter librespot
# (09_PIEGES.md, D-20). Python du système,
# bibliothèque standard seulement.

import json, os, queue, shlex, subprocess, sys, threading, time

# --- Réglages -----------------------------------------------------------------
RUN_DIR       = os.environ.get("RADIO_RUN_DIR", "/run/spotysalon-radio")
ETAT_FILE     = f"{RUN_DIR}/etat"
BOUTON_FILE   = os.environ.get("RADIO_BOUTON", "/run/spotysalon/bouton")
FACADE_FILE   = os.environ.get("RADIO_FACADE", "/run/spotysalon/etat")
META_FILE     = os.environ.get("RADIO_META", "/run/librespot/meta.env")
REGLAGES_FILE = os.environ.get("RADIO_REGLAGES", "/etc/spotysalon/reglages.json")
ASOUND_FILE   = os.environ.get("RADIO_ASOUND", "/etc/asound.conf")
MPG123        = shlex.split(os.environ.get("RADIO_MPG123", "mpg123 -R --rate 44100 -o alsa -a radio"))
AMIXER        = shlex.split(os.environ.get("RADIO_AMIXER", "amixer -c 1 -q"))
REGLAGE_SPOTIFY = "Spotify"        # softvol d'asound.conf, devant le mélangeur (D-28)

BOUTONS        = ("2", "3", "4")   # D-17 : BP2 à BP4
SPOTIFY_INITIAL = 50               # LIBRESPOT_INITIAL_VOLUME (/etc/raspotify/conf)
SPOTIFY_PLAGE_DB = 60.0            # plage de la courbe « log » de librespot (défaut)
CORRECTION_MIN, CORRECTION_MAX = -20, 20   # dB, D-29
PAS_S          = 0.2               # boucle principale (G1)
REGLAGES_PERIODE_S = 2.0
VIVANT_S       = 5.0               # état réécrit au moins toutes les 5 s
CONNEXION_MAX_S = 15.0             # pas de son au bout de ce délai : échec
RELANCE_S      = 5.0               # attente avant de se reconnecter
ESSAIS_MAX     = 3                 # échecs de suite avant d'abandonner
LECTURE_STABLE_S = 30.0            # une lecture plus longue remet les échecs à 0
ARRET_S        = 1.0               # QUIT laissé à mpg123 avant de le tuer
GARDE_S        = 10.0              # Spotify remis à 100 % si aucune radio


def lire_cles(chemin):
    d = {}
    try:
        with open(chemin, encoding="utf-8", errors="ignore") as f:
            for ligne in f:
                if "=" in ligne:
                    k, v = ligne.split("=", 1)
                    d[k.strip()] = v.strip()
    except OSError:
        pass
    return d


def librespot_vivant(pid):
    if not pid.isdigit():
        return True
    try:
        with open(f"/proc/{pid}/comm", encoding="utf-8") as f:
            return f.read().strip() == "librespot"
    except OSError:
        return False


def spotify_joue(meta=None):
    """Comme facade.py : STATE=playing et librespot toujours là."""
    meta = lire_cles(META_FILE) if meta is None else meta
    return meta.get("STATE") == "playing" and librespot_vivant(meta.get("LIBRESPOT_PID", ""))


def volume_radio(meta, correction_db):
    """Volume mpg123 (pourcentage d'amplitude) au niveau de Spotify (D-29).

    librespot (mixeur logiciel, courbe « log ») applique au volume v (0 à 1)
    le gain 10^(plage/20 × (v − 1)) ; mpg123 VOLUME est un gain linéaire en
    pourcentage. Sans volume connu : le volume initial de librespot."""
    try:
        brut = int(meta.get("VOLUME", ""))
    except ValueError:
        brut = SPOTIFY_INITIAL * 65535 // 100
    v = min(max(brut, 0), 65535) / 65535
    if v <= 0:
        return 0.0
    gain = 10 ** (SPOTIFY_PLAGE_DB / 20 * (v - 1)) * 10 ** (correction_db / 20)
    return round(min(gain * 100, 100.0), 2)


def melangeur_present():
    """dmix et périphérique « radio » dans asound.conf (D-20, D-28)."""
    try:
        with open(ASOUND_FILE, encoding="utf-8", errors="ignore") as f:
            lignes = [l.split("#", 1)[0].split() for l in f]
    except OSError:
        return False
    dmix = any(l[:2] == ["type", "dmix"] for l in lignes)
    radio = any(l[:1] == ["pcm.radio"] for l in lignes)
    return dmix and radio


def regler_spotify(pourcent):
    """Volume ALSA de Spotify (0 = muet) ; faux si le réglage n'existe pas
    encore (librespot n'a encore rien joué depuis le démarrage)."""
    try:
        p = subprocess.run(AMIXER + ["sset", REGLAGE_SPOTIFY, f"{pourcent}%"],
                           capture_output=True, text=True, timeout=3)
        return p.returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


def lire_reglages():
    """(stations {n: (nom, url)}, correction en dB) ; vides / 0 si absent."""
    try:
        with open(REGLAGES_FILE, encoding="utf-8") as f:
            r = json.load(f)
    except (OSError, ValueError):
        r = {}
    if not isinstance(r, dict):
        r = {}
    boutons = r.get("boutons") if isinstance(r.get("boutons"), dict) else {}
    stations = {}
    for n in BOUTONS:
        b = boutons.get(n) if isinstance(boutons.get(n), dict) else {}
        nom, url = b.get("nom", ""), b.get("url", "")
        if isinstance(nom, str) and isinstance(url, str) and nom.strip() and url.strip():
            stations[n] = (nom.strip(), url.strip())
    c = r.get("correction_radio")
    ok = isinstance(c, int) and not isinstance(c, bool) and CORRECTION_MIN <= c <= CORRECTION_MAX
    return stations, (c if ok else 0)


def date_fichier(chemin):
    try:
        return os.stat(chemin).st_mtime
    except OSError:
        return 0.0


def une_ligne(s):
    """Valeur sur une seule ligne, pour les fichiers KEY=valeur."""
    return " ".join(str(s).split())[:120]


def titre_icy(ligne):
    """StreamTitle='…'; d'une ligne @I ICY-META, ou None."""
    i = ligne.find("StreamTitle='")
    if i < 0:
        return None
    reste = ligne[i + len("StreamTitle='"):]
    fin = reste.find("';")
    return une_ligne(reste[:fin] if fin >= 0 else reste.rstrip("'; \r\n"))


class Lecteur:
    """Un processus mpg123 -R par lecture ; ses lignes arrivent dans une file."""

    def __init__(self, url, volume):
        self.lignes = queue.Queue()
        self.proc = subprocess.Popen(MPG123, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                     stderr=subprocess.STDOUT, text=True, encoding="utf-8",
                                     errors="replace", bufsize=1)
        threading.Thread(target=self._lire, daemon=True).start()
        self.envoyer("SILENCE")          # pas de ligne @F à chaque trame
        self.envoyer(f"VOLUME {volume:g}")
        self.envoyer(f"LOAD {url}")

    def _lire(self):
        for ligne in self.proc.stdout:
            self.lignes.put(ligne.rstrip("\r\n"))
        self.lignes.put(None)            # fin du processus

    def envoyer(self, commande):
        try:
            self.proc.stdin.write(commande + "\n")
            self.proc.stdin.flush()
        except (OSError, ValueError):
            pass

    def arreter(self):
        self.envoyer("QUIT")
        try:
            self.proc.wait(timeout=ARRET_S)
        except subprocess.TimeoutExpired:
            self.proc.kill()
            try:
                self.proc.wait(timeout=ARRET_S)
            except subprocess.TimeoutExpired:
                pass


class Radio:
    def __init__(self):
        self.lecteur = None
        self.bouton = None               # station voulue (BPn) ou None
        self.station = ""
        self.url = ""
        self.etat = "arret"              # arret | connexion | lecture
        self.titre = ""
        self.message = ("", "")
        self.message_ts = 0
        self.echecs = 0
        self.debut = 0.0                 # début de la tentative ou de la lecture
        self.relance_a = None            # heure de la prochaine reconnexion
        self.stations, self.correction = lire_reglages()
        self.volume = volume_radio(lire_cles(META_FILE), self.correction)
        self.date_reglages = date_fichier(REGLAGES_FILE)
        self.dernier_reglages = time.monotonic()
        self.dernier_ecrit = 0.0
        self.dernier_appui = self.lire_appui()     # un ancien appui n'est pas rejoué
        self.etat_facade = lire_cles(FACADE_FILE).get("ETAT", "")
        self.spotify_avant = spotify_joue()
        self.spotify_muet = False
        self.derniere_garde = 0.0          # Spotify remis à 100 % dès la 1re passe
        self.ecrire()

    # --- fichier d'état -------------------------------------------------------
    def ecrire(self):
        os.makedirs(RUN_DIR, exist_ok=True)
        tmp = f"{ETAT_FILE}.tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            f.write(f"ETAT={self.etat}\nBOUTON={self.bouton or ''}\n"
                    f"STATION={une_ligne(self.station)}\nTITRE={une_ligne(self.titre)}\n"
                    f"MESSAGE1={une_ligne(self.message[0])}\nMESSAGE2={une_ligne(self.message[1])}\n"
                    f"MESSAGE_TS={self.message_ts}\nUPDATED_TS={int(time.time())}\n")
        os.replace(tmp, ETAT_FILE)
        self.dernier_ecrit = time.monotonic()

    def annoncer(self, ligne1, ligne2, journal):
        self.message = (ligne1, ligne2)
        self.message_ts = int(time.time())
        print(journal, flush=True)
        self.ecrire()

    # --- lecture --------------------------------------------------------------
    def muet(self, oui):
        """Spotify muet pendant la radio (D-28), remis à 100 % ensuite."""
        if regler_spotify(0 if oui else 100):
            if oui != self.spotify_muet:
                print("Spotify muet" if oui else "Spotify audible", flush=True)
        elif oui:
            print("réglage Spotify introuvable (librespot n'a encore rien joué ?)", flush=True)
        self.spotify_muet = oui

    def demarrer(self, n):
        self.couper()
        self.muet(True)
        nom, url = self.stations[n]
        self.bouton, self.station, self.url = n, nom, url
        self.echecs = 0
        print(f"radio BP{n} : {nom} ({url})", flush=True)
        self.lancer()

    def lancer(self):
        self.relance_a = None
        self.titre = ""
        self.etat = "connexion"
        self.debut = time.monotonic()
        try:
            self.lecteur = Lecteur(self.url, self.volume)
        except OSError as e:             # mpg123 absent ou impossible à lancer
            self.lecteur = None
            self.arreter("Radio : mpg123", "introuvable", f"mpg123 impossible à lancer : {e}")
            return
        self.ecrire()

    def couper(self):
        if self.lecteur:
            self.lecteur.arreter()
            self.lecteur = None

    def arreter(self, ligne1="", ligne2="", cause="arrêt"):
        self.couper()
        etait = self.bouton
        self.bouton, self.station, self.url, self.titre = None, "", "", ""
        self.etat = "arret"
        self.relance_a = None
        if etait:
            print(f"radio arrêtée ({cause})", flush=True)
            self.muet(False)
        if ligne1:
            self.annoncer(ligne1, ligne2, f"message : {ligne1} / {ligne2}")
        else:
            self.ecrire()

    def echec(self, raison):
        """Flux perdu ou illisible : nouvelle tentative, puis abandon."""
        self.couper()
        if self.etat == "lecture" and time.monotonic() - self.debut >= LECTURE_STABLE_S:
            self.echecs = 0
        self.echecs += 1
        print(f"radio BP{self.bouton} : {raison} (échec {self.echecs}/{ESSAIS_MAX})", flush=True)
        if self.echecs >= ESSAIS_MAX:
            self.arreter(f"BP{self.bouton} : flux", "indisponible", "trop d'échecs")
            return
        self.etat, self.titre = "connexion", ""
        self.relance_a = time.monotonic() + RELANCE_S
        self.ecrire()

    def traiter_ligne(self, ligne):
        if ligne is None:
            self.echec("mpg123 s'est arrêté")
        elif ligne.startswith("@E"):
            self.echec(ligne[2:].strip() or "erreur de mpg123")
        elif ligne.startswith("@P 0"):
            # fin du flux ; ignorée juste après le lancement (aucun flux chargé)
            if self.etat == "lecture" or time.monotonic() - self.debut > 2.0:
                self.echec("fin du flux")
        elif ligne.startswith("@S") or ligne.startswith("@P 2"):
            if self.etat != "lecture":
                self.etat = "lecture"
                self.debut = time.monotonic()
                print(f"radio BP{self.bouton} : en lecture", flush=True)
                self.ecrire()
        elif ligne.startswith("@I") and "StreamTitle=" in ligne:
            titre = titre_icy(ligne)
            if titre is not None and titre != self.titre:
                self.titre = titre
                self.ecrire()

    # --- appuis ---------------------------------------------------------------
    def lire_appui(self):
        b = lire_cles(BOUTON_FILE)
        return (b.get("APPUIS", ""), b.get("UPDATED_TS", ""), b.get("BOUTON", ""))

    def appui(self, n):
        if n not in BOUTONS:
            return
        if self.bouton == n:
            self.arreter(cause=f"BP{n} appuyé de nouveau")
        elif n not in self.stations:
            self.annoncer(f"BP{n} : aucune", "station reglee", f"BP{n} : aucune station réglée")
        elif not melangeur_present():
            self.annoncer("Radio impossible", "melangeur absent", f"BP{n} refusé : pas de dmix dans {ASOUND_FILE}")
        else:
            self.demarrer(n)

    # --- boucle ---------------------------------------------------------------
    def passe(self):
        maintenant = time.monotonic()

        appui = self.lire_appui()
        if appui != self.dernier_appui:
            self.dernier_appui = appui
            self.appui(appui[2])

        # Passage en veille (M/A ou veille automatique) : la radio s'arrête.
        # Seulement au changement : un appui en veille est inscrit juste avant
        # le réveil par facade.py.
        etat_facade = lire_cles(FACADE_FILE).get("ETAT", "")
        if etat_facade != self.etat_facade:
            self.etat_facade = etat_facade
            if etat_facade == "veille" and self.bouton:
                self.arreter(cause="veille")

        # Spotify relancé du téléphone (passage à la lecture) : la dernière
        # source demandée l'emporte (D-28). Un changement de morceau garde
        # STATE=playing (hook) et ne compte pas.
        meta = lire_cles(META_FILE)
        joue = spotify_joue(meta)
        if joue and not self.spotify_avant and self.bouton:
            self.arreter(cause="Spotify relancé")
        self.spotify_avant = joue

        # Garde : aucune radio, Spotify toujours audible (plantage, démarrage)
        if not self.bouton and maintenant - self.derniere_garde >= GARDE_S:
            self.derniere_garde = maintenant
            regler_spotify(100)
            self.spotify_muet = False

        if self.lecteur:
            try:
                while True:
                    self.traiter_ligne(self.lecteur.lignes.get_nowait())
                    if not self.lecteur:
                        break
            except queue.Empty:
                pass
        if self.bouton and self.etat == "connexion" and self.lecteur \
                and maintenant - self.debut > CONNEXION_MAX_S:
            self.echec("pas de son au bout de 15 s")
        if self.bouton and self.relance_a is not None and maintenant >= self.relance_a:
            self.lancer()

        # Stations et volume changés par la page de réglage (D-15)
        if maintenant - self.dernier_reglages >= REGLAGES_PERIODE_S:
            self.dernier_reglages = maintenant
            date = date_fichier(REGLAGES_FILE)
            if date != self.date_reglages:
                self.date_reglages = date
                self.stations, self.correction = lire_reglages()
                print(f"réglages relus : correction {self.correction:+d} dB, stations {sorted(self.stations)}", flush=True)

        # Niveau de Spotify (téléphone) et correction : suivis en direct (D-29)
        volume = volume_radio(meta, self.correction)
        if volume != self.volume:
            self.volume = volume
            if self.lecteur:
                self.lecteur.envoyer(f"VOLUME {volume:g}")
                print(f"volume radio : {volume:g} % (niveau de Spotify, correction {self.correction:+d} dB)", flush=True)

        if maintenant - self.dernier_ecrit >= VIVANT_S:
            self.ecrire()


def main():
    os.umask(0o022)                      # P3 : lisible par lcd-watcher et facade
    radio = Radio()
    print(f"démarré : stations {sorted(radio.stations)}, volume radio {radio.volume:g} %, "
          f"mélangeur {'présent' if melangeur_present() else 'ABSENT'}", flush=True)
    try:
        while True:
            try:
                radio.passe()
            except OSError as e:         # /run momentanément indisponible
                print(f"erreur : {e}", file=sys.stderr, flush=True)
                time.sleep(1)
            time.sleep(PAS_S)
    finally:
        radio.couper()


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        pass
