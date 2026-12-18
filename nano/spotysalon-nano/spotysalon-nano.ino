// -----------------------------------------------------------------------------
// Projet    : SpotySalon - programme de l'Arduino Nano (carte d'interface)
// Fichier   : nano/spotysalon-nano/spotysalon-nano.ino
// Version   : v1.5  (2026-12-18)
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
// Carte     : Arduino Nano, ATmega328P, clone CH340 ; IDE : « Arduino Nano »,
//             processeur « ATmega328P (Old Bootloader) ».
// Protocole : nano/README.md (impulsions sur JP1-6 / A7, trames de 3 octets,
//             CRC-8). Le Nano ne lit aucun bouton : le Pi tient l'état (G2).
// Port série: 115200 bauds, journal des états et des trames ; commandes de
//             test équivalentes aux trames (e0, e1, n64, s2, s255, h).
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

// --- Comportement -------------------------------------------------------------
const unsigned long PAS_CHENILLARD_MS = 160;   // avance de la tête
const unsigned long TRAINEE_MS = 480;          // extinction en fondu derrière la tête
const unsigned long DELAI_SILENCE_MS = 7000;   // sans trame : retour en attente
const unsigned long PERIODE_RESPIRATION_MS = 4000;
const uint8_t RESPIRATION_MIN = 8, RESPIRATION_MAX = 150;  // niveaux perçus
const uint8_t NIVEAU_DEFAUT = 50;              // rapport cyclique 10/255 (origine)

enum Etat : uint8_t { CHENILLARD, ATTENTE_PI, VEILLE, MARCHE };
// Journal des redémarrages en EEPROM : octets 0..15 = MCUSR, 16 = prochain
const uint8_t EE_NB = 16, EE_INDEX = 16;

Etat etat = CHENILLARD;
uint8_t niveauMarche = NIVEAU_DEFAUT;
uint8_t surbrillance = 255;
unsigned long debutEtatMs = 0;
unsigned long derniereTrameMs = 0;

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
    case VEILLE: return "veille";
    default: return "marche";
  }
}

// Niveau perçu (0..255) -> rapport cyclique, correction approchée de l'oeil.
uint8_t pwmPercu(uint8_t niveau) {
  return (uint8_t)(((uint16_t)niveau * niveau + 254) / 255);
}

void ecrireLed(uint8_t i, uint8_t niveau) {
  analogWrite(LEDS[i], pwmPercu(niveau));
}

void toutesLeds(uint8_t niveau) {
  for (uint8_t i = 0; i < NB_LED; i++) ecrireLed(i, niveau);
}

void changerEtat(Etat e) {
  if (e == etat) return;
  if (etat == CHENILLARD) {
    digitalWrite(BROCHE_PI, HIGH);  // le Pi, une fois l'alimentation stable
    Serial.println(F("Pi alimenté"));
  }
  etat = e;
  debutEtatMs = millis();
  Serial.print(F("ETAT "));
  Serial.println(nomEtat(e));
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
    if (etat != CHENILLARD) changerEtat(val ? MARCHE : VEILLE);
  } else if (cmd == CMD_NIVEAU) {
    niveauMarche = val;
  } else if (cmd == CMD_SURBRILLANCE) {
    surbrillance = (val < NB_LED) ? val : 255;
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

// Commandes de test : e0 / e1, n<niveau>, s<index>, h.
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
        Serial.println(surbrillance);
      }
      n = 0;
    } else if (n < sizeof(ligne) - 1) {
      ligne[n++] = c;
    }
  }
}

// Affichage des LED selon l'état (appelé à chaque tour).
void afficher() {
  unsigned long t = millis() - debutEtatMs;
  switch (etat) {
    case CHENILLARD: {
      // gauche -> droite puis droite -> gauche ; chaque LED s'éteint en
      // fondu pendant TRAINEE_MS après le passage de la tête
      const uint8_t nbPas = 2 * NB_LED;
      if (t >= nbPas * PAS_CHENILLARD_MS + TRAINEE_MS) {
        toutesLeds(0);
        changerEtat(ATTENTE_PI);
        break;
      }
      uint8_t pasCourant = t / PAS_CHENILLARD_MS;
      if (pasCourant >= nbPas) pasCourant = nbPas - 1;
      for (uint8_t i = 0; i < NB_LED; i++) {
        // dernier pas où la tête était sur la LED i (aller : i, retour : 2n-1-i)
        int8_t dernier = -1;
        if (pasCourant >= nbPas - 1 - i) dernier = nbPas - 1 - i;
        else if (pasCourant >= i) dernier = i;
        uint8_t niveau = 0;
        if (dernier >= 0) {
          unsigned long depuis = t - (unsigned long)dernier * PAS_CHENILLARD_MS;
          if (depuis < TRAINEE_MS) niveau = 255 - (uint8_t)(255UL * depuis / TRAINEE_MS);
        }
        ecrireLed(i, niveau);
      }
      break;
    }
    case ATTENTE_PI: {
      // double clignotement court de M/A toutes les 1,5 s
      unsigned long p = t % 1500;
      bool allume = p < 80 || (p >= 240 && p < 320);
      for (uint8_t i = 0; i < NB_LED; i++) ecrireLed(i, (i == LED_MA && allume) ? 200 : 0);
      break;
    }
    case VEILLE: {
      // respiration de M/A (triangle sur le niveau perçu)
      unsigned long p = t % PERIODE_RESPIRATION_MS;
      unsigned long demi = PERIODE_RESPIRATION_MS / 2;
      unsigned long x = p < demi ? p : PERIODE_RESPIRATION_MS - p;
      uint8_t niveau = RESPIRATION_MIN + (uint8_t)((RESPIRATION_MAX - RESPIRATION_MIN) * x / demi);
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
  }
  Serial.begin(115200);
  Serial.println(F("SpotySalon nano v1.5 #cNumaProd"));
  Serial.print(F("Redémarrage :"));
  afficherCause(cause);
  Serial.println();
  debutEtatMs = millis();
  Serial.println(F("ETAT chenillard"));
}

void loop() {
  recevoir();
  lireTest();
  if ((etat == VEILLE || etat == MARCHE) && millis() - derniereTrameMs > DELAI_SILENCE_MS) {
    Serial.println(F("Pi silencieux"));
    changerEtat(ATTENTE_PI);
  }
  afficher();
}
