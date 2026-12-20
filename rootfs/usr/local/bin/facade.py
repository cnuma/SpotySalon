#!/usr/bin/env python3
# -----------------------------------------------------------------------------
# Project   : SpotySalon - face avant : veille / marche, liaison Pi -> Nano
# File      : /usr/local/bin/facade.py
# Version   : v1.7  (2026-12-20)
# Signature : #cNumaProd
# Changelog : v1.0 état veille / marche tenu par le Pi (D-10, D-12) : bouton
#                  M/A (GPIO17), passage en marche quand une lecture démarre,
#                  état écrit dans /run/spotysalon/etat pour lcd-watcher,
#                  trames envoyées au Nano sur GPIO11 (nano/README.md)
#           v1.1 retour en veille après 15 min sans lecture (T24, D-14) :
#                pause, arrêt ou librespot absent ; le Nano éteint alors
#                l'ampli (D-13)
#           v1.2 boutons BP2, BP3, BP4 (GPIO9, 10, 22 ; T17, D-18) : un appui
#                réveille le boîtier (donc l'ampli), met la LED du bouton
#                en surbrillance et s'inscrit dans /run/spotysalon/bouton
#           v1.3 délai de veille lu dans /etc/spotysalon/reglages.json (page
#                de réglage, T18, D-19) : 5 à 120 min ou « jamais », relu
#                quand le fichier change ; 15 min s'il manque ou est invalide
#           v1.4 attente de l'heure (T33, D-24) : tant que l'horloge n'est pas
#                synchronisée et librespot pas lancé, aucune trame ETAT (le
#                Nano garde son animation d'attente), trame ATTENTE à la
#                place ; boutons et lecture ignorés pendant ce temps
#           v1.5 phase du démarrage pour l'écran (T35, D-25) : pendant
#                l'attente, ETAT=attente et PHASE=reseau|heure|spotify dans
#                /run/spotysalon/etat ; puis ETAT=veille comme avant
#           v1.6 radios en direct (T20, D-17, D-21) : une radio en cours
#                (radio.py, /run/spotysalon-radio/etat) compte comme une
#                lecture (pas de veille automatique, passage en marche) ; la
#                surbrillance suit la radio en cours, effacée quand elle
#                s'arrête, 3 s après un appui pour laisser radio.py répondre
#           v1.7 boutons de la page d'accueil (T38, D-29) : une demande
#                déposée par reglages.py dans /run/reglages-web/appui est
#                traitée comme un appui sur BP2 à BP4 (réveil, surbrillance,
#                /run/spotysalon/bouton) ; « arret » vaut un second appui
#                sur la station en cours ; demande de plus de 10 s, ou
#                pendant l'attente de l'heure, ignorée
# -----------------------------------------------------------------------------
# Seul propriétaire de GPIO17, GPIO11, GPIO9, GPIO10 et GPIO22 (G2). Python du
# système : il faut python3-libgpiod (API v1), absent de /opt/lcd-venv. Ne touche jamais à
# raspotify.service (P2) ; une panne de ce service laisse la musique jouer.

import json, os, sys, time

try:
    import gpiod
except ImportError:                      # simulation sur le PC
    gpiod = None

# --- Réglages -----------------------------------------------------------------
CHIP        = "gpiochip0"
GPIO_MA     = 17          # JP1-1, bouton M/A (pont 10 k / 20 k : appui = 1)
GPIO_LIEN   = 11          # JP1-6, ligne de BP1 vers l'entrée A7 du Nano
# Boutons radio (D-17, D-18) : numéro du bouton = index de sa LED sur le Nano.
# BP1 (GPIO11) porte la liaison, BP5 (GPIO27) est en défaut (T21) : non lus.
BOUTONS     = {2: 9, 3: 10, 4: 22}   # BPn -> GPIO (pont 10 k / 20 k : appui = 1)
SANS_SURBRILLANCE = 255
RUN_DIR     = os.environ.get("FACADE_RUN_DIR", "/run/spotysalon")
ETAT_FILE   = f"{RUN_DIR}/etat"
BOUTON_FILE = f"{RUN_DIR}/bouton"
META_FILE   = os.environ.get("FACADE_META", "/run/librespot/meta.env")
RADIO_FILE  = os.environ.get("FACADE_RADIO", "/run/spotysalon-radio/etat")
RADIO_VIEUX_S = 15        # radio.py réécrit son état toutes les 5 s
# T38 : appuis demandés par la page d'accueil (reglages-web, seul à l'écrire)
APPUI_PAGE_FILE = os.environ.get("FACADE_APPUI_PAGE", "/run/reglages-web/appui")
APPUI_PAGE_PERIODE_S = 0.25
APPUI_PAGE_VIEUX_S = 10.0
SURBRILLANCE_DELAI_S = 3.0  # après un appui, temps laissé à radio.py (D-21)
# Écrit par systemd-timesyncd à la première synchronisation (D-24)
HEURE_OK_FILE = "/run/systemd/timesync/synchronized"

PAS_S          = 0.02     # boucle principale (G1 : sommeil entre les passes)
ANTIREBOND     = 3        # passes stables pour valider un appui / relâchement
META_PERIODE_S = 0.5
VIVANT_S       = 2.0      # ETAT renvoyé au moins toutes les 2 s
NIVEAU_PERIODE_S = 30.0
NIVEAU_MARCHE  = 50       # niveau perçu des LED en marche (origine : 10/255)
INACTIVITE_ENV = os.environ.get("FACADE_INACTIVITE_S")   # tests : prime sur le fichier
INACTIVITE_S   = float(INACTIVITE_ENV or 15 * 60)         # D-14 : défaut
REGLAGES_FILE  = os.environ.get("FACADE_REGLAGES", "/etc/spotysalon/reglages.json")
REGLAGES_PERIODE_S = 5.0
VEILLE_MIN, VEILLE_MAX = 5, 120                           # D-19 (minutes)
PRET_PERIODE_S = 1.0      # attente de l'heure : contrôle toutes les secondes

# Protocole (nano/README.md) : durées des impulsions hautes, en secondes
T_DEBUT, T_BIT0, T_BIT1, T_BAS = 0.012, 0.002, 0.006, 0.002
CMD_ETAT, CMD_NIVEAU, CMD_SURBRILLANCE, CMD_ATTENTE = 0x01, 0x02, 0x03, 0x04


def crc8(octets):
    crc = 0
    for b in octets:
        crc ^= b
        for _ in range(8):
            crc = ((crc << 1) ^ 0x07) & 0xFF if crc & 0x80 else (crc << 1) & 0xFF
    return crc


def trame_bits(cmd, val):
    """24 bits, poids fort d'abord : commande, valeur, CRC-8."""
    mot = (cmd << 16) | (val << 8) | crc8((cmd, val))
    return [(mot >> (23 - i)) & 1 for i in range(24)]


def attendre_jusqu_a(t):
    # attente active courte : time.sleep() dépasse de plusieurs centaines de µs
    while time.perf_counter() < t:
        pass


class Lignes:
    """GPIO17 et boutons en entrée ; GPIO11 en entrée au repos, en sortie pour une trame."""

    def __init__(self):
        self.chip = gpiod.Chip(CHIP)
        self.ma = self.chip.get_line(GPIO_MA)
        self.ma.request(consumer="facade", type=gpiod.LINE_REQ_DIR_IN)
        self.lien = self.chip.get_line(GPIO_LIEN)
        self.lien.request(consumer="facade", type=gpiod.LINE_REQ_DIR_IN)
        self.boutons = {}
        for n, gpio in BOUTONS.items():
            ligne = self.chip.get_line(gpio)
            ligne.request(consumer="facade", type=gpiod.LINE_REQ_DIR_IN)
            self.boutons[n] = ligne

    def ma_appuye(self):
        return self.ma.get_value() == 1

    def boutons_appuyes(self):
        return {n: ligne.get_value() == 1 for n, ligne in self.boutons.items()}

    def envoyer(self, cmd, val):
        bits = trame_bits(cmd, val)
        self.lien.release()
        self.lien.request(consumer="facade", type=gpiod.LINE_REQ_DIR_OUT, default_vals=[0])
        try:
            t = time.perf_counter() + T_BAS
            attendre_jusqu_a(t)
            for duree in [T_DEBUT] + [T_BIT1 if b else T_BIT0 for b in bits]:
                self.lien.set_value(1)
                t += duree
                attendre_jusqu_a(t)
                self.lien.set_value(0)
                t += T_BAS
                attendre_jusqu_a(t)
        finally:
            self.lien.set_value(0)
            self.lien.release()
            self.lien.request(consumer="facade", type=gpiod.LINE_REQ_DIR_IN)


def lire_meta(chemin=None):
    d = {}
    try:
        with open(chemin or META_FILE, encoding="utf-8", errors="ignore") as f:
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


def lecture_en_cours(meta):
    return meta.get("STATE") == "playing" and librespot_vivant(meta.get("LIBRESPOT_PID", ""))


def lire_radio():
    """État de radio.py s'il est récent (service vivant), sinon {}."""
    r = lire_meta(RADIO_FILE)
    try:
        frais = time.time() - int(r.get("UPDATED_TS", "0")) <= RADIO_VIEUX_S
    except ValueError:
        frais = False
    return r if frais else {}


def radio_en_cours(r=None):
    """Radio en connexion ou en lecture."""
    r = lire_radio() if r is None else r
    return r.get("ETAT") in ("connexion", "lecture")


def bouton_radio(r):
    """Bouton de la radio en cours (surbrillance), ou SANS_SURBRILLANCE."""
    b = r.get("BOUTON", "")
    if radio_en_cours(r) and b.isdigit() and int(b) in BOUTONS:
        return int(b)
    return SANS_SURBRILLANCE
def librespot_lance():
    """Vrai si un processus librespot tourne (raspotify passé son attente de l'heure)."""
    try:
        pids = [p for p in os.listdir("/proc") if p.isdigit()]
    except OSError:
        return False
    return any(librespot_vivant(p) for p in pids)


def systeme_pret():
    """D-24 : horloge synchronisée et librespot lancé."""
    return os.path.exists(HEURE_OK_FILE) and librespot_lance()


def route_par_defaut():
    """Vrai si une route par défaut IPv4 est active (réseau prêt)."""
    try:
        with open("/proc/net/route", encoding="utf-8") as f:
            next(f, None)
            for ligne in f:
                champs = ligne.split()
                if len(champs) > 3 and champs[1] == "00000000" and int(champs[3], 16) & 1:
                    return True
    except (OSError, ValueError):
        pass
    return False


def phase_demarrage():
    """D-25 : ce qu'attend le démarrage, affiché par lcd-watcher."""
    if not route_par_defaut():
        return "reseau"
    if not os.path.exists(HEURE_OK_FILE):
        return "heure"
    return "spotify"


def lire_inactivite():
    """Délai en secondes, None pour « jamais » (D-19) ; défaut si invalide."""
    if INACTIVITE_ENV:
        return INACTIVITE_S
    try:
        with open(REGLAGES_FILE, encoding="utf-8") as f:
            veille = json.load(f).get("veille")
    except (OSError, ValueError, AttributeError):
        return INACTIVITE_S
    if veille == "jamais":
        return None
    if isinstance(veille, int) and not isinstance(veille, bool) and VEILLE_MIN <= veille <= VEILLE_MAX:
        return veille * 60.0
    return INACTIVITE_S


def date_reglages():
    try:
        return os.stat(REGLAGES_FILE).st_mtime
    except OSError:
        return 0.0


def texte_delai(inactivite):
    return "jamais" if inactivite is None else f"{inactivite / 60:g} min"


def ecrire_etat(etat, reveils, phase=""):
    """Écriture atomique, lisible par lcd-watcher (P3) ; PHASE en attente (D-25)."""
    os.makedirs(RUN_DIR, exist_ok=True)
    tmp = f"{ETAT_FILE}.tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(f"ETAT={etat}\nREVEILS={reveils}\n")
        if phase:
            f.write(f"PHASE={phase}\n")
        f.write(f"UPDATED_TS={int(time.time())}\n")
    os.replace(tmp, ETAT_FILE)


def ecrire_bouton(n, appuis):
    """Dernier appui, pour le lecteur de radios (T20) ; écriture atomique (P3)."""
    os.makedirs(RUN_DIR, exist_ok=True)
    tmp = f"{BOUTON_FILE}.tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(f"BOUTON={n}\nAPPUIS={appuis}\nUPDATED_TS={int(time.time())}\n")
    os.replace(tmp, BOUTON_FILE)


def lire_appui_page():
    """(identifiant, demande, âge en s) de la dernière demande de la page ;
    identifiant vide si aucune ou illisible."""
    d = lire_meta(APPUI_PAGE_FILE)
    try:
        age = time.time() - int(d.get("UPDATED_TS", ""))
    except ValueError:
        return "", "", 0.0
    return d.get("ID", ""), d.get("APPUI", ""), age


class Antirebond:
    """Vrai une seule fois par appui validé (ANTIREBOND passes stables)."""

    def __init__(self):
        self.stable = 0
        self.appui_en_cours = False

    def appui_valide(self, appuye):
        if appuye == self.appui_en_cours:
            self.stable = 0
            return False
        self.stable += 1
        if self.stable < ANTIREBOND:
            return False
        self.appui_en_cours = appuye
        self.stable = 0
        return appuye


class Facade:
    def __init__(self, lignes, pret=systeme_pret, phase=phase_demarrage):
        self.lignes = lignes
        self.pret = pret                   # D-24 : fin de l'attente de l'heure
        self.phase_fn = phase              # D-25 : phase affichée par l'écran
        self.attente = not pret()          # service relancé, Pi prêt : pas d'attente
        self.phase = ""
        self.dernier_pret = 0.0
        self.etat = "veille"               # D-12 : veille après la mise sous tension
        self.reveils = 0
        self.lecture = False
        self.stable = 0
        self.appui_en_cours = False
        self.dernier_meta = 0.0
        self.dernier_vivant = 0.0
        self.dernier_niveau = 0.0
        self.derniere_activite = time.monotonic()  # lecture en cours ou passage en marche
        self.boutons = {n: Antirebond() for n in BOUTONS}
        self.appuis = 0
        self.surbrillance = SANS_SURBRILLANCE
        self.dernier_bouton = -SURBRILLANCE_DELAI_S   # aucun appui récent
        self.appui_page = lire_appui_page()[0]    # une ancienne demande n'est pas rejouée
        self.dernier_appui_page = 0.0
        self.inactivite = lire_inactivite()
        self.date_reglages = date_reglages()
        self.dernier_reglages = time.monotonic()
        if self.attente:
            self.phase = self.phase_fn()
            ecrire_etat("attente", self.reveils, self.phase)
        else:
            ecrire_etat(self.etat, self.reveils)

    def changer(self, etat, cause):
        if etat == self.etat:
            return
        self.etat = etat
        if etat == "marche":
            self.reveils += 1
            self.derniere_activite = time.monotonic()
        ecrire_etat(self.etat, self.reveils)
        print(f"{etat} ({cause})", flush=True)
        if etat == "veille":
            self.surbrillance = SANS_SURBRILLANCE   # rien de mis en avant au réveil suivant
            self.envoyer_surbrillance()
        self.envoyer_etat()

    def envoyer_surbrillance(self):
        self.lignes.envoyer(CMD_SURBRILLANCE, self.surbrillance)

    def bouton(self, n):
        """Appui validé sur BPn : réveil (D-18), surbrillance, trace pour T20."""
        self.appuis += 1
        ecrire_bouton(n, self.appuis)
        print(f"bouton BP{n}", flush=True)
        self.surbrillance = n
        self.envoyer_surbrillance()
        self.dernier_bouton = time.monotonic()     # D-21 : radio.py répond d'abord
        self.derniere_activite = time.monotonic()  # D-14 : le délai repart
        self.changer("marche", f"bouton BP{n}")

    def traiter_appui_page(self):
        ident, demande, age = lire_appui_page()
        if not ident or ident == self.appui_page:
            return
        self.appui_page = ident
        if age > APPUI_PAGE_VIEUX_S:
            print(f"page : demande « {demande} » trop ancienne, ignorée", flush=True)
            return
        if demande == "arret":
            n = bouton_radio(lire_radio())
            if n == SANS_SURBRILLANCE:
                print("page : arrêt demandé, aucune radio en cours", flush=True)
                return
        elif demande.isdigit() and int(demande) in BOUTONS:
            n = int(demande)
        else:
            print(f"page : demande « {demande[:20]} » inconnue, ignorée", flush=True)
            return
        print(f"page : {demande}", flush=True)
        self.bouton(n)

    def envoyer_etat(self):
        self.lignes.envoyer(CMD_ETAT, 1 if self.etat == "marche" else 0)
        self.dernier_vivant = time.monotonic()

    def passe_attente(self, maintenant):
        """Attente de l'heure (D-24) : pas d'ETAT, donc le Nano reste dans son
        animation d'attente ; boutons suivis (antirebond) mais sans effet.
        Rend vrai quand l'attente se termine."""
        self.appui_en_cours = self.lignes.ma_appuye()
        self.stable = 0
        for n, appuye in self.lignes.boutons_appuyes().items():
            self.boutons[n].appui_en_cours = appuye
            self.boutons[n].stable = 0
        if maintenant - self.dernier_pret >= PRET_PERIODE_S:
            self.dernier_pret = maintenant
            self.appui_page = lire_appui_page()[0]    # D-24 : ignorée pendant l'attente
            if self.pret():
                self.attente = False
                self.dernier_niveau = self.dernier_vivant = 0.0   # tout part dans cette même passe
                self.derniere_activite = maintenant
                ecrire_etat(self.etat, self.reveils)          # veille : l'écran s'éteint
                print("heure synchronisée et librespot lancé : fin de l'attente", flush=True)
                return True
            phase = self.phase_fn()
            if phase != self.phase:
                self.phase = phase
                ecrire_etat("attente", self.reveils, phase)
                print(f"attente : {phase}", flush=True)
        if maintenant - self.dernier_vivant >= VIVANT_S:
            self.lignes.envoyer(CMD_ATTENTE, 1)
            self.dernier_vivant = time.monotonic()
        return False

    def passe(self):
        maintenant = time.monotonic()
        if self.attente and not self.passe_attente(maintenant):
            return

        # Bouton M/A : bascule à l'appui validé, puis attend le relâchement
        appuye = self.lignes.ma_appuye()
        if appuye != self.appui_en_cours:
            self.stable += 1
            if self.stable >= ANTIREBOND:
                self.appui_en_cours = appuye
                self.stable = 0
                if appuye:
                    self.changer("veille" if self.etat == "marche" else "marche", "bouton M/A")
        else:
            self.stable = 0

        # Boutons radio : chacun son antirebond, un appui maintenu compte une fois
        for n, appuye in self.lignes.boutons_appuyes().items():
            if self.boutons[n].appui_valide(appuye):
                self.bouton(n)

        # Boutons de la page d'accueil (T38) : comme un appui réel
        if maintenant - self.dernier_appui_page >= APPUI_PAGE_PERIODE_S:
            self.dernier_appui_page = maintenant
            self.traiter_appui_page()

        # Lecture lancée depuis le téléphone : passage en marche (D-10)
        if maintenant - self.dernier_meta >= META_PERIODE_S:
            self.dernier_meta = maintenant
            radio = lire_radio()
            lecture = lecture_en_cours(lire_meta()) or radio_en_cours(radio)
            if lecture and not self.lecture:
                self.changer("marche", "lecture")
            self.lecture = lecture
            if lecture:
                self.derniere_activite = maintenant
            # Surbrillance : le bouton de la radio en cours, sinon aucun (D-21)
            if self.etat == "marche" and maintenant - self.dernier_bouton >= SURBRILLANCE_DELAI_S:
                voulu = bouton_radio(radio)
                if voulu != self.surbrillance:
                    self.surbrillance = voulu
                    self.envoyer_surbrillance()

        # Délai de veille changé par la page de réglage (D-19)
        if maintenant - self.dernier_reglages >= REGLAGES_PERIODE_S:
            self.dernier_reglages = maintenant
            date = date_reglages()
            if date != self.date_reglages:
                self.date_reglages = date
                self.inactivite = lire_inactivite()
                print(f"délai de veille : {texte_delai(self.inactivite)}", flush=True)

        # En marche sans lecture depuis le délai : veille (D-14) ; jamais si None
        if (self.etat == "marche" and not self.lecture and self.inactivite is not None
                and maintenant - self.derniere_activite >= self.inactivite):
            self.changer("veille", f"{texte_delai(self.inactivite)} sans lecture")

        # Nano : niveau et surbrillance de temps en temps (perdus si le Nano
        # redémarre), état toutes les 2 s
        if maintenant - self.dernier_niveau >= NIVEAU_PERIODE_S:
            self.dernier_niveau = maintenant
            self.lignes.envoyer(CMD_NIVEAU, NIVEAU_MARCHE)
            self.envoyer_surbrillance()
        if maintenant - self.dernier_vivant >= VIVANT_S:
            self.envoyer_etat()


def main():
    os.umask(0o022)                        # P3 : lisible par lcd-watcher
    if gpiod is None:
        print("python3-libgpiod absent", file=sys.stderr)
        return 1
    facade = Facade(Lignes())
    print(f"démarré : {facade.etat}, délai de veille : {texte_delai(facade.inactivite)}"
          ", attente de l'heure et de librespot", flush=True)
    while True:
        try:
            facade.passe()
        except OSError as e:               # GPIO ou /run momentanément indisponible
            print(f"erreur : {e}", file=sys.stderr, flush=True)
            time.sleep(1)
        time.sleep(PAS_S)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        pass
