// -----------------------------------------------------------------------------
// Projet    : SpotySalon - programme de l'Arduino Nano (carte d'interface)
// Fichier   : nano/spotysalon-nano/spotysalon-nano.ino
// Version   : v1.12 (2026-12-20)
// Signature : #cNumaProd
// Journal   : v1.0 réécriture complète (T16, D-10) : Pi alimenté dès la mise
//             sous tension, chenillard, attente du Pi, veille (LED M/A qui
//             respire), marche (LED à niveau réduit, surbrillance d'un
//             bouton), réception des ordres du Pi sur la ligne de BP1.
//             v1.1 chenillard plus lent avec traînée en fondu (propriétaire) ;
//             niveau de marche par défaut 50 (rapport cyclique 10/255, celui
//             du programme d'origine).
//             v1.2 Pi alimenté à la fin du chenillard (environ 3 s après la
//             mise sous tension) au lieu de la première instruction : le
//             Nano restait bloqué à la mise sous tension ; cause du dernier
//             redémarrage (MCUSR) écrite sur le port série.
//             v1.3 mise sous tension progressive du Pi (impulsions de plus
//             en plus longues sur D2 pendant 400 ms) : le chenillard se
//             jouait deux fois (Nano redémarré par l'appel de courant) ;
//             commande de test d (état interne et LED).
//             v1.4 rampe retirée (chenillard -> Pi en 9 s au lieu de 0,4 s,
//             transistor à moitié ouvert) ; cause de chaque redémarrage
//             gardée en EEPROM (16 derniers) : commandes r (relire), z
//             (effacer), pour comprendre les redémarrages en boucle sans
//             USB.
//             v1.5 LED de M/A sur D11 et de BP5 sur D10 (inversées au relevé)
//             v1.6 attente du Pi : chenillard en boucle au lieu du double
//             clignotement de M/A (démarrage et Pi silencieux) ; au premier
//             ordre d'état, fin propre : toutes les LED à 100 %, puis
//             extinction une à une de M/A vers BP5, puis l'état demandé
//             (veille : M/A respire) (propriétaire). Pause noire de 400 ms
//             autour de la mise sous tension du Pi (appel de courant).
//             v1.7 extinction de fin vers la gauche : de BP5 vers M/A, qui
//             s'éteint en dernier puis respire (propriétaire).
//             v1.8 attente du Pi : M/A respire, le chenillard tourne sur
//             BP1 à BP5 (propriétaire) ; le premier aller-retour, avant la
//             mise sous tension du Pi, garde les six LED.
//             v1.9 attente du Pi : vague douce sur BP1 à BP5 (chaque LED
//             respire, décalée de sa voisine) au lieu du chenillard
//             (propriétaire) ; M/A n'est plus écrite deux fois par tour
//             (0 puis son niveau), cause des à-coups de sa respiration.
//             v1.10 télécommande de l'ampli Harman Kardon par une LED
//             infrarouge sur D4 (T23, D-13) : au passage en marche, mise en
//             marche (C03F) puis entrée VID3 (CE31) ; au retour en veille,
//             C03F puis arrêt (9F60) ; protocole NEC, constructeur 80 70,
//             porteuse 38 kHz produite par le programme ; commandes de test
//             a1, a0, i<code>.
//             v1.11 liaison filaire vers la prise « Remote IR Input » de
//             l'ampli (AVR 235, T31) : chaque code NEC sort aussi sur D7,
//             sans porteuse (enveloppe : 5 V pendant les salves, 0 V au
//             repos), en même temps que la LED de D4, gardée ; sens réglable
//             sans téléversement et gardé en EEPROM (octet 17) : commande
//             f0 (sortie coupée, haute impédance), f1 (5 V pendant les
//             salves, défaut), f2 (0 V pendant les salves), f (afficher).
//             v1.12 attente de l'heure (T34, D-24) : à la trame ATTENTE 1
//             reçue pendant la vague, les six LED respirent ensemble (fondu
//             d'une seconde depuis la vague) ; fin par la trame ETAT, comme
//             la vague ; Pi silencieux 7 s : retour à la vague ; commande de
//             test t1.
// Carte     : Arduino Nano, clone CH340, ATmega168 (Nano d'origine) ; IDE :
//             « Arduino Nano », processeur « ATmega168 ». Compile aussi pour
//             un ATmega328P (« ATmega328P (Old Bootloader) »).
// Protocole : nano/README.md (impulsions sur JP1-6 / A7, trames de 3 octets,
//             CRC-8). Le Nano ne lit aucun bouton : le Pi tient l'état (G2).
// Port série: 115200 bauds, journal des états et des trames ; commandes de
//             test équivalentes aux trames (e0, e1, n64, s2, s255, h) ;
//             ampli : a1 (allumer), a0 (éteindre), ic03f (un code) ;
//             liaison filaire : f0, f1, f2, f (v1.11) ; t1 : comme la
//             trame ATTENTE 1 (v1.12).
// Attention : un redémarrage du Nano (téléversement, ouverture du port série
//             avec DTR) fait retomber D2 : le Pi est coupé quelques secondes.
// -----------------------------------------------------------------------------

#include <EEPROM.h>

// --- Brochage (docs/codex/00_CONTEXT.md § 2, relevé du 18 déc. 2026) ---------
const uint8_t BROCHE_PI = 2;      // D2 -> Q7 -> IRF4905 : 1 = Pi alimenté
const uint8_t BROCHE_LIEN = A7;   // JP1-6 (BP1), entrée analogique seulement
const uint8_t NB_LED = 6;
// Index = bouton de gauche à droite : 0 M/A, 1 BP1 ... 5 BP5
const uint8_t LEDS[NB_LED] = {11, 3, 5, 6, 9, 10};
const uint8_t LED_MA = 0;
// LED infrarouge par un transistor (00_CONTEXT.md § 2) : 1 = LED allumée.
// Broche libre quelconque : la porteuse est produite par le programme (D3,
// sortie MLI du Timer2 que prend IRremote, allume la LED de BP1).
const uint8_t BROCHE_IR = 4;
// Liaison filaire vers la prise « Remote IR Input » de l'ampli (T31) : même
// code NEC que D4, sans porteuse ; câblage D7 -> 220 ohms -> pointe du jack
// 3,5 mm, masse -> corps (docs/images/ir_filaire.svg).
const uint8_t BROCHE_FILAIRE = 7;

// --- Protocole (nano/README.md) -----------------------------------------------
const int SEUIL_HAUT = 300;       // sur 1023 : Pi à 3,3 V ~ 650
const int SEUIL_BOUTON = 900;     // appui humain au +5V ~ 1023
const unsigned long DEBUT_MIN_US = 9000, DEBUT_MAX_US = 16000;
const unsigned long BIT_MIN_US = 1000, BIT_SEUIL_US = 4000, BIT_MAX_US = 8000;
const unsigned long BLANC_MAX_US = 6000;   // bas entre deux impulsions
const uint8_t NB_BITS = 24;                // commande, valeur, CRC-8

const uint8_t CMD_ETAT = 0x01;            // 0 veille, 1 marche
const uint8_t CMD_NIVEAU = 0x02;          // niveau perçu des LED en marche
const uint8_t CMD_SURBRILLANCE = 0x03;    // index 0..5, 255 = aucune
const uint8_t CMD_ATTENTE = 0x04;         // 1 : Pi vivant, heure ou Spotify pas prêts (D-24)

// --- Comportement -------------------------------------------------------------
const unsigned long PAS_CHENILLARD_MS = 160;   // avance de la tête
const unsigned long TRAINEE_MS = 480;          // extinction en fondu derrière la tête
const uint8_t PAS_ALLER_RETOUR = 2 * (NB_LED - 1);  // M/A -> BP5 -> M/A : 10 pas
const unsigned long NOIR_PI_MS = 400;          // LED éteintes, Pi alimenté au milieu
const unsigned long MONTEE_MS = 300;           // fin : montée en fondu à 100 %
const unsigned long PLEIN_MS = 500;            // fin : toutes à 100 %
const unsigned long VAGUE_PAS_MS = 120;        // fin : décalage d'une LED à l'autre
const unsigned long VAGUE_FONDU_MS = 200;      // fin : extinction de chaque LED
const unsigned long PERIODE_ONDE_MS = 3000;    // attente : respiration de chaque LED
const unsigned long DECALAGE_ONDE_MS = 400;    // attente : retard d'une LED sur sa voisine de gauche
const uint8_t ONDE_MIN = 4, ONDE_MAX = 180;    // niveaux perçus
const unsigned long PERIODE_ENSEMBLE_MS = 3000; // attente de l'heure : respiration commune des six
const unsigned long FONDU_ENSEMBLE_MS = 1000;   // passage de la vague à la respiration commune
const unsigned long DELAI_SILENCE_MS = 7000;   // sans trame : retour en attente
const unsigned long PERIODE_RESPIRATION_MS = 4000;
const uint8_t RESPIRATION_MIN = 8, RESPIRATION_MAX = 150;  // niveaux perçus
const uint8_t NIVEAU_DEFAUT = 50;              // rapport cyclique 10/255 (origine)

// --- Ampli Harman Kardon : protocole NEC (D-13) -------------------------------
// Trame : 9 ms de porteuse, 4,5 ms de silence, 32 bits poids faible d'abord
// (constructeur 0x80, 0x70, puis commande et son complément), 562 µs de fin.
// Codes du propriétaire, écrits commande puis complément (C03F = 0xC0, 0x3F).
const uint8_t NEC_ADRESSE_1 = 0x80, NEC_ADRESSE_2 = 0x70;
const uint16_t IR_MARCHE = 0xC03F, IR_VID3 = 0xCE31, IR_ARRET = 0x9F60;
const uint8_t IR_ENVOIS = 2;                   // trame répétée (codes sans bascule)
const unsigned long IR_PERIODE_MS = 108;       // période de répétition NEC
struct EtapeIr { uint16_t code; unsigned long apresMs; };  // depuis le début
// VID3 envoyé deux fois : l'ampli ignore les ordres pendant sa mise en marche
// (délais à ajuster au test I3).
const EtapeIr ALLUMAGE[] = {{IR_MARCHE, 0}, {IR_VID3, 3000}, {IR_VID3, 6000}};
const EtapeIr EXTINCTION[] = {{IR_MARCHE, 0}, {IR_ARRET, 1000}};

// Nouvel état à la fin : les numéros affichés par d ne changent pas.
enum Etat : uint8_t { CHENILLARD, ATTENTE_PI, FIN_ATTENTE, VEILLE, MARCHE, ATTENTE_HEURE };
// Journal des redémarrages en EEPROM : octets 0..15 = MCUSR, 16 = prochain
const uint8_t EE_NB = 16, EE_INDEX = 16;
// Octet 17 : sens de la liaison filaire (hors journal, gardé par z).
const uint8_t EE_FILAIRE = 17;
enum ModeFilaire : uint8_t { FIL_COUPE = 0, FIL_ACTIF_HAUT = 1, FIL_ACTIF_BAS = 2 };

Etat etat = CHENILLARD;
uint8_t niveauMarche = NIVEAU_DEFAUT;
uint8_t surbrillance = 255;
unsigned long debutEtatMs = 0;
unsigned long derniereTrameMs = 0;
bool piAlimente = false;
Etat etatVise = VEILLE;            // état demandé par le Pi, appliqué après la fin
uint8_t niveauLed[NB_LED];         // dernier niveau perçu écrit (départ de la fin)
uint8_t niveauDepart[NB_LED];      // niveaux à l'entrée de l'attente de l'heure (fondu)

// Ampli
bool ampliAllume = false;          // dernier ordre envoyé ; éteint après mise sous tension
const EtapeIr *sequenceIr = 0;
uint8_t nbEtapesIr = 0, etapeIr = 0;
unsigned long debutSequenceIrMs = 0;
volatile uint8_t *portIr;
uint8_t masqueIr;
uint8_t modeFilaire = FIL_ACTIF_HAUT;
volatile uint8_t *portFil;
uint8_t masqueFil;

// Réception
bool haut = false;
bool enTrame = false;
unsigned long frontUs = 0;
uint32_t trame = 0;
uint8_t nbBits = 0;

void noterRedemarrage(uint8_t cause) {
  uint8_t i = EEPROM.read(EE_INDEX);
  if (i >= EE_NB) i = 0;
  EEPROM.update(i, cause);
  EEPROM.update(EE_INDEX, (uint8_t)((i + 1) % EE_NB));
}

void afficherCause(uint8_t cause) {
  if (cause == 0xFF) { Serial.print(F(" (vide)")); return; }
  if (cause & _BV(PORF)) Serial.print(F(" mise sous tension"));
  if (cause & _BV(EXTRF)) Serial.print(F(" reset"));
  if (cause & _BV(BORF)) Serial.print(F(" chute de tension"));
  if (cause & _BV(WDRF)) Serial.print(F(" chien de garde"));
  if ((cause & 0x0F) == 0) Serial.print(F(" inconnue (effacée par le chargeur)"));
}

const char *nomEtat(Etat e) {
  switch (e) {
    case CHENILLARD: return "chenillard";
    case ATTENTE_PI: return "attente du Pi";
    case FIN_ATTENTE: return "fin de l'attente";
    case VEILLE: return "veille";
    case ATTENTE_HEURE: return "attente de l'heure";
    default: return "marche";
  }
}

// Niveau perçu (0..255) -> rapport cyclique, correction approchée de l'oeil.
uint8_t pwmPercu(uint8_t niveau) {
  return (uint8_t)(((uint16_t)niveau * niveau + 254) / 255);
}

void ecrireLed(uint8_t i, uint8_t niveau) {
  niveauLed[i] = niveau;
  analogWrite(LEDS[i], pwmPercu(niveau));
}

void toutesLeds(uint8_t niveau) {
  for (uint8_t i = 0; i < NB_LED; i++) ecrireLed(i, niveau);
}

// --- Émission infrarouge -------------------------------------------------------
// Porteuse 38 kHz : 421 cycles à 16 MHz par période, LED allumée 152 cycles
// (36 %). La boucle elle-même prend 28 cycles (relevé au désassemblage,
// avr-gcc 7.3, 18 déc. 2026) : à revoir si le compilateur change.
// Interruptions coupées pendant chaque salve pour une fréquence régulière
// (au plus 9 ms : millis() prend un peu de retard, sans effet ici).
// Durée donnée en périodes de porteuse, calculée à la compilation.
#define PERIODES(us) ((unsigned int)((us) * 38UL / 1000UL))

// Liaison filaire (T31) : état de repos et état « salve » de D7, selon le sens.
inline void filaireRepos() {
  if (modeFilaire == FIL_ACTIF_BAS) *portFil |= masqueFil;
  else *portFil &= ~masqueFil;
}

inline void filaireSalve() {
  if (modeFilaire == FIL_ACTIF_HAUT) *portFil |= masqueFil;
  else if (modeFilaire == FIL_ACTIF_BAS) *portFil &= ~masqueFil;
}

void reglerFilaire(uint8_t mode) {
  modeFilaire = mode > FIL_ACTIF_BAS ? (uint8_t)FIL_ACTIF_HAUT : mode;
  if (modeFilaire == FIL_COUPE) {
    pinMode(BROCHE_FILAIRE, INPUT);   // haute impédance : rien n'est imposé
    *portFil &= ~masqueFil;           // sans résistance de tirage interne
  } else {
    filaireRepos();                   // niveau de repos avant de passer en sortie
    pinMode(BROCHE_FILAIRE, OUTPUT);
  }
}

void afficherFilaire() {
  Serial.print(F("FILAIRE D7 "));
  if (modeFilaire == FIL_COUPE) Serial.println(F("coupée (f0)"));
  else if (modeFilaire == FIL_ACTIF_HAUT) Serial.println(F("5 V pendant les salves (f1)"));
  else Serial.println(F("0 V pendant les salves (f2)"));
}

void salveIr(unsigned int n) {
  uint8_t sreg = SREG;
  cli();
  filaireSalve();                      // hors de la boucle : porteuse inchangée
  while (n--) {
    *portIr |= masqueIr;
    __builtin_avr_delay_cycles(140);
    *portIr &= ~masqueIr;
    __builtin_avr_delay_cycles(253);   // 421 - 140 - 28 (boucle)
  }
  filaireRepos();
  SREG = sreg;
}

void silenceIr(unsigned int us) {
  *portIr &= ~masqueIr;
  while (us > 10000) { delayMicroseconds(10000); us -= 10000; }
  delayMicroseconds(us);
}

void octetNec(uint8_t b) {
  for (uint8_t i = 0; i < 8; i++) {   // poids faible d'abord
    salveIr(PERIODES(562));
    silenceIr((b & 1) ? 1687 : 562);
    b >>= 1;
  }
}

// Bloquant : environ 68 ms par trame (une trame du Pi en cours peut être
// perdue : rejetée, le Pi la répète).
void envoyerNec(uint16_t code) {
  Serial.print(F("IR "));
  Serial.println(code, HEX);
  for (uint8_t k = 0; k < IR_ENVOIS; k++) {
    unsigned long debut = millis();
    salveIr(PERIODES(9000));
    silenceIr(4500);
    octetNec(NEC_ADRESSE_1);
    octetNec(NEC_ADRESSE_2);
    octetNec((uint8_t)(code >> 8));
    octetNec((uint8_t)code);
    salveIr(PERIODES(562));
    silenceIr(0);
    if (k + 1 < IR_ENVOIS) {
      unsigned long ecoule = millis() - debut;
      if (ecoule < IR_PERIODE_MS) delay(IR_PERIODE_MS - ecoule);
    }
  }
}

void lancerSequenceIr(const EtapeIr *etapes, uint8_t nb, const __FlashStringHelper *nom) {
  sequenceIr = etapes;
  nbEtapesIr = nb;
  etapeIr = 0;
  debutSequenceIrMs = millis();
  Serial.print(F("AMPLI "));
  Serial.println(nom);
}

void allumerAmpli() {
  ampliAllume = true;
  lancerSequenceIr(ALLUMAGE, sizeof(ALLUMAGE) / sizeof(ALLUMAGE[0]), F("allumage"));
}

void eteindreAmpli() {
  ampliAllume = false;
  lancerSequenceIr(EXTINCTION, sizeof(EXTINCTION) / sizeof(EXTINCTION[0]), F("extinction"));
}

// Envoie l'étape suivante de la séquence quand son heure est venue (appelé à
// chaque tour).
void servirIr() {
  if (etapeIr >= nbEtapesIr) return;
  if (millis() - debutSequenceIrMs < sequenceIr[etapeIr].apresMs) return;
  envoyerNec(sequenceIr[etapeIr].code);
  etapeIr++;
}

void changerEtat(Etat e) {
  if (e == etat) return;
  etat = e;
  debutEtatMs = millis();
  if (e == ATTENTE_HEURE) {
    for (uint8_t i = 0; i < NB_LED; i++) niveauDepart[i] = niveauLed[i];
  }
  Serial.print(F("ETAT "));
  Serial.println(nomEtat(e));
  // Ampli (D-13) : sur le dernier ordre envoyé, pas sur l'état précédent,
  // pour ne rien renvoyer après un retour du Pi (attente puis même état).
  if (e == MARCHE && !ampliAllume) allumerAmpli();
  else if (e == VEILLE && ampliAllume) eteindreAmpli();
}

uint8_t crc8(uint8_t a, uint8_t b) {          // polynôme 0x07, valeur initiale 0
  uint8_t crc = 0;
  uint8_t octets[2] = {a, b};
  for (uint8_t k = 0; k < 2; k++) {
    crc ^= octets[k];
    for (uint8_t i = 0; i < 8; i++) {
      crc = (crc & 0x80) ? (uint8_t)((crc << 1) ^ 0x07) : (uint8_t)(crc << 1);
    }
  }
  return crc;
}

// Ordre reçu (trame valide ou commande de test du port série).
void appliquer(uint8_t cmd, uint8_t val, bool parLien) {
  derniereTrameMs = millis();
  Serial.print(parLien ? F("TRAME ") : F("TEST  "));
  Serial.print(cmd);
  Serial.print(' ');
  Serial.println(val);
  if (cmd == CMD_ETAT) {
    Etat demande = val ? MARCHE : VEILLE;
    if (etat == ATTENTE_PI || etat == ATTENTE_HEURE) {
      etatVise = demande;
      changerEtat(FIN_ATTENTE);
    } else if (etat == FIN_ATTENTE) {
      etatVise = demande;
    } else if (etat != CHENILLARD) {
      changerEtat(demande);
    }
  } else if (cmd == CMD_NIVEAU) {
    niveauMarche = val;
  } else if (cmd == CMD_SURBRILLANCE) {
    surbrillance = (val < NB_LED) ? val : 255;
  } else if (cmd == CMD_ATTENTE) {
    // Seulement depuis la vague (démarrage, D-24) ; ailleurs, simple « Pi
    // vivant » comme jusqu'à v1.11.
    if (val && etat == ATTENTE_PI) changerEtat(ATTENTE_HEURE);
  }
}

void abandonner() {
  enTrame = false;
  nbBits = 0;
  trame = 0;
}

// Échantillonne la ligne et décode les impulsions (non bloquant).
void recevoir() {
  int v = analogRead(BROCHE_LIEN);
  unsigned long maintenant = micros();
  if (v >= SEUIL_BOUTON) {          // appui humain sur BP1 : rien à décoder
    abandonner();
    haut = false;
    return;
  }
  bool niveauHaut = v >= SEUIL_HAUT;
  if (niveauHaut && !haut) {        // front montant
    if (enTrame && maintenant - frontUs > BLANC_MAX_US) abandonner();
    haut = true;
    frontUs = maintenant;
  } else if (!niveauHaut && haut) { // front descendant
    unsigned long duree = maintenant - frontUs;
    haut = false;
    frontUs = maintenant;
    if (duree >= DEBUT_MIN_US && duree <= DEBUT_MAX_US) {
      enTrame = true;
      nbBits = 0;
      trame = 0;
    } else if (enTrame && duree >= BIT_MIN_US && duree <= BIT_MAX_US) {
      trame = (trame << 1) | (duree >= BIT_SEUIL_US ? 1 : 0);
      if (++nbBits == NB_BITS) {
        uint8_t cmd = (uint8_t)(trame >> 16);
        uint8_t val = (uint8_t)(trame >> 8);
        uint8_t crc = (uint8_t)trame;
        if (crc == crc8(cmd, val)) {
          appliquer(cmd, val, true);
        } else {
          Serial.println(F("TRAME rejetée (CRC)"));
        }
        abandonner();
      }
    } else {
      abandonner();
    }
  } else if (haut && maintenant - frontUs > DEBUT_MAX_US) {
    abandonner();                   // trop long pour le Pi : parasite
  } else if (!haut && enTrame && maintenant - frontUs > BLANC_MAX_US) {
    abandonner();
  }
}

// Commandes de test : e0 / e1, n<niveau>, s<index>, h ; a1 / a0 (ampli),
// i<code hexadécimal> (un code NEC, par exemple ic03f) ; f0 / f1 / f2 / f
// (liaison filaire : coupée, 5 V ou 0 V pendant les salves, afficher) ;
// t1 (comme la trame ATTENTE 1).
void lireTest() {
  static char ligne[12];
  static uint8_t n = 0;
  while (Serial.available()) {
    char c = Serial.read();
    if (c == '\n' || c == '\r') {
      if (n == 0) continue;
      ligne[n] = '\0';
      int val = atoi(ligne + 1);
      if (ligne[0] == 'e') appliquer(CMD_ETAT, val ? 1 : 0, false);
      else if (ligne[0] == 'n') appliquer(CMD_NIVEAU, (uint8_t)constrain(val, 0, 255), false);
      else if (ligne[0] == 's') appliquer(CMD_SURBRILLANCE, (uint8_t)constrain(val, 0, 255), false);
      else if (ligne[0] == 't') appliquer(CMD_ATTENTE, (uint8_t)constrain(val, 0, 255), false);
      else if (ligne[0] == 'a') {
        if (val) allumerAmpli(); else eteindreAmpli();
      }
      else if (ligne[0] == 'i') {
        envoyerNec((uint16_t)strtoul(ligne + 1, 0, 16));
      }
      else if (ligne[0] == 'f') {
        if (ligne[1] != '\0' && val >= FIL_COUPE && val <= FIL_ACTIF_BAS) {
          reglerFilaire((uint8_t)val);
          EEPROM.update(EE_FILAIRE, modeFilaire);
        }
        afficherFilaire();
      }
      else if (ligne[0] == 'd') {
        Serial.print(F("etat="));
        Serial.print((uint8_t)etat);
        Serial.print(F(" depuis_ms="));
        Serial.print(millis() - debutEtatMs);
        Serial.print(F(" derniere_trame_ms="));
        Serial.print(millis() - derniereTrameMs);
        Serial.print(F(" D2="));
        Serial.print(digitalRead(BROCHE_PI));
        Serial.print(F(" OCR1B="));
        Serial.print(OCR1B);
        Serial.print(F(" TCCR1A="));
        Serial.println(TCCR1A, HEX);
      }
      else if (ligne[0] == 'r') {
        uint8_t i = EEPROM.read(EE_INDEX);
        if (i >= EE_NB) i = 0;
        Serial.println(F("Redémarrages, du plus ancien au plus récent :"));
        for (uint8_t k = 0; k < EE_NB; k++) {
          uint8_t c = EEPROM.read((i + k) % EE_NB);
          Serial.print(F("  0x"));
          Serial.print(c, HEX);
          afficherCause(c);
          Serial.println();
        }
      }
      else if (ligne[0] == 'z') {
        for (uint8_t k = 0; k <= EE_INDEX; k++) EEPROM.update(k, k == EE_INDEX ? 0 : 0xFF);
        Serial.println(F("Journal des redémarrages effacé"));
      }
      else if (ligne[0] == 'h') {
        Serial.print(F("ETAT "));
        Serial.print(nomEtat(etat));
        Serial.print(F(", niveau "));
        Serial.print(niveauMarche);
        Serial.print(F(", surbrillance "));
        Serial.print(surbrillance);
        Serial.print(F(", ampli "));
        Serial.println(ampliAllume ? F("allumé") : F("éteint"));
        afficherFilaire();
      }
      n = 0;
    } else if (n < sizeof(ligne) - 1) {
      ligne[n++] = c;
    }
  }
}

// Chenillard aller-retour M/A -> BP5 -> M/A en boucle ; chaque LED s'éteint
// en fondu pendant TRAINEE_MS après le passage de la tête.
// premiere : index de la première LED du chenillard (0 : les six, 1 : BP1 à BP5).
uint8_t positionTete(unsigned long pas, uint8_t premiere) {
  uint8_t nb = NB_LED - premiere;
  uint8_t ar = 2 * (nb - 1);
  uint8_t p = pas % ar;
  return premiere + (p < nb ? p : ar - p);
}

// Respiration (triangle sur le niveau perçu), départ au minimum.
uint8_t respiration(unsigned long t) {
  unsigned long p = t % PERIODE_RESPIRATION_MS;
  unsigned long demi = PERIODE_RESPIRATION_MS / 2;
  unsigned long x = p < demi ? p : PERIODE_RESPIRATION_MS - p;
  return RESPIRATION_MIN + (uint8_t)((RESPIRATION_MAX - RESPIRATION_MIN) * x / demi);
}

void chenillard(unsigned long t, uint8_t premiere) {
  unsigned long pas = t / PAS_CHENILLARD_MS;
  uint8_t niveau[NB_LED] = {0};
  for (unsigned long j = 0; j * PAS_CHENILLARD_MS < TRAINEE_MS + PAS_CHENILLARD_MS && j <= pas; j++) {
    unsigned long depuis = t - (pas - j) * PAS_CHENILLARD_MS;
    if (depuis >= TRAINEE_MS) continue;
    uint8_t n = 255 - (uint8_t)(255UL * depuis / TRAINEE_MS);
    uint8_t i = positionTete(pas - j, premiere);
    if (n > niveau[i]) niveau[i] = n;
  }
  for (uint8_t i = premiere; i < NB_LED; i++) ecrireLed(i, niveau[i]);
}

// Respiration adoucie (smoothstep) pour des sommets et des creux sans à-coup :
// p dans la période, départ au minimum.
uint8_t respirationLisse(unsigned long p, unsigned long periode) {
  unsigned long demi = periode / 2;
  uint32_t x = (uint32_t)(p < demi ? p : periode - p) * 1000UL / demi;  // 0..1000
  uint32_t lisse = x * x * (3000UL - 2UL * x) / 1000000UL;               // 0..1000
  return ONDE_MIN + (uint8_t)((ONDE_MAX - ONDE_MIN) * lisse / 1000UL);
}

// Vague douce : LED i respire avec un retard de i décalages (vers la droite).
uint8_t onde(unsigned long t, uint8_t i) {
  unsigned long p = (t + (NB_LED - i) * DECALAGE_ONDE_MS) % PERIODE_ONDE_MS;
  return respirationLisse(p, PERIODE_ONDE_MS);
}

// Affichage des LED selon l'état (appelé à chaque tour).
void afficher() {
  unsigned long t = millis() - debutEtatMs;
  switch (etat) {
    case CHENILLARD: {
      // un aller-retour, puis noir : le Pi est alimenté au milieu du noir
      // (appel de courant, 09_PIEGES.md), puis le chenillard reprend en boucle
      unsigned long passe = (PAS_ALLER_RETOUR + 1UL) * PAS_CHENILLARD_MS + TRAINEE_MS;
      if (t < passe) {
        chenillard(t, 0);
      } else {
        toutesLeds(0);
        if (!piAlimente && t >= passe + NOIR_PI_MS / 2) {
          digitalWrite(BROCHE_PI, HIGH);
          piAlimente = true;
          Serial.println(F("Pi alimenté"));
        }
        if (t >= passe + NOIR_PI_MS) changerEtat(ATTENTE_PI);
      }
      break;
    }
    case ATTENTE_PI:
      for (uint8_t i = 1; i < NB_LED; i++) ecrireLed(i, onde(t, i));  // BP1 à BP5
      ecrireLed(LED_MA, respiration(t));
      break;
    case ATTENTE_HEURE: {
      // les six respirent ensemble (T34) ; fondu depuis la vague au début
      uint8_t commun = respirationLisse(t % PERIODE_ENSEMBLE_MS, PERIODE_ENSEMBLE_MS);
      for (uint8_t i = 0; i < NB_LED; i++) {
        uint8_t niveau = commun;
        if (t < FONDU_ENSEMBLE_MS) {
          int16_t ecart = (int16_t)commun - niveauDepart[i];
          niveau = (uint8_t)(niveauDepart[i] + (int16_t)((int32_t)ecart * (int32_t)t / (int32_t)FONDU_ENSEMBLE_MS));
        }
        ecrireLed(i, niveau);
      }
      break;
    }
    case FIN_ATTENTE: {
      // montée à 100 %, plein, puis extinction une à une de BP5 vers M/A
      unsigned long debutVague = MONTEE_MS + PLEIN_MS;
      if (t >= debutVague + (NB_LED - 1) * VAGUE_PAS_MS + VAGUE_FONDU_MS) {
        toutesLeds(0);
        changerEtat(etatVise);
        break;
      }
      for (uint8_t i = 0; i < NB_LED; i++) {
        uint8_t niveau;
        if (t < MONTEE_MS) {
          // depuis le niveau courant, sans jamais redescendre
          uint8_t monte = (uint8_t)(255UL * t / MONTEE_MS);
          niveau = niveauLed[i] > monte ? niveauLed[i] : monte;
        } else {
          unsigned long debutLed = debutVague + (NB_LED - 1 - i) * VAGUE_PAS_MS;
          if (t < debutLed) niveau = 255;
          else if (t < debutLed + VAGUE_FONDU_MS) niveau = 255 - (uint8_t)(255UL * (t - debutLed) / VAGUE_FONDU_MS);
          else niveau = 0;
        }
        ecrireLed(i, niveau);
      }
      break;
    }
    case VEILLE: {
      uint8_t niveau = respiration(t);
      for (uint8_t i = 0; i < NB_LED; i++) ecrireLed(i, i == LED_MA ? niveau : 0);
      break;
    }
    case MARCHE:
      for (uint8_t i = 0; i < NB_LED; i++) ecrireLed(i, i == surbrillance ? 255 : niveauMarche);
      break;
  }
}

void setup() {
  uint8_t cause = MCUSR;            // cause du redémarrage, avant effacement
  MCUSR = 0;
  noterRedemarrage(cause);
  pinMode(BROCHE_PI, OUTPUT);
  digitalWrite(BROCHE_PI, LOW);     // Pi alimenté à la fin du chenillard (D-10)
  for (uint8_t i = 0; i < NB_LED; i++) {
    pinMode(LEDS[i], OUTPUT);
    digitalWrite(LEDS[i], LOW);
    niveauLed[i] = 0;
  }
  pinMode(BROCHE_IR, OUTPUT);
  digitalWrite(BROCHE_IR, LOW);
  portIr = portOutputRegister(digitalPinToPort(BROCHE_IR));
  masqueIr = digitalPinToBitMask(BROCHE_IR);
  portFil = portOutputRegister(digitalPinToPort(BROCHE_FILAIRE));
  masqueFil = digitalPinToBitMask(BROCHE_FILAIRE);
  reglerFilaire(EEPROM.read(EE_FILAIRE));   // 0xFF (jamais écrit) : défaut f1
  Serial.begin(115200);
  Serial.println(F("SpotySalon nano v1.12 #cNumaProd"));
  Serial.print(F("Redémarrage :"));
  afficherCause(cause);
  Serial.println();
  afficherFilaire();
  debutEtatMs = millis();
  Serial.println(F("ETAT chenillard"));
}

void loop() {
  recevoir();
  lireTest();
  if ((etat == VEILLE || etat == MARCHE || etat == ATTENTE_HEURE)
      && millis() - derniereTrameMs > DELAI_SILENCE_MS) {
    Serial.println(F("Pi silencieux"));
    changerEtat(ATTENTE_PI);
  }
  afficher();
  servirIr();
}
