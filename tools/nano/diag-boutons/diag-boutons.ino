// -----------------------------------------------------------------------------
// Projet    : SpotySalon - diagnostic de la carte d'interface (Arduino Nano)
// Fichier   : tools/nano/diag-boutons/diag-boutons.ino  (outil ponctuel)
// Version   : v1.2  (2026-12-18)
// Signature : #cNumaProd
// Journal   : v1.0 lecture des 6 boutons (tension), LED une par une,
//             Pi alimenté en permanence (T16)
//             v1.1 carte corrigée : ATmega168 (propriétaire), pas de
//             changement de code
//             v1.2 Nano remplacé par un ATmega328P (ancien chargeur)
// Carte     : Arduino Nano, ATmega328P, clone CH340 ; IDE : « Arduino Nano »,
//             processeur « ATmega328P (Old Bootloader) » (compile aussi
//             pour ATmega168)
// Usage     : moniteur série à 115200 bauds, fin de ligne indifférente.
//   Appuyer sur chaque bouton : le programme affiche la ligne JP1, l'entrée
//   du Nano et la tension lue. Commandes : 1 à 6 allume la seule LED n
//   (D3, D5, D6, D9, D10, D11), 0 éteint tout, a allume tout, v affiche les
//   six tensions, h l'aide.
// Brochage  : schéma « Volumio » du 21 mars 2022 (docs/codex/00_CONTEXT.md).
//   D2 commande Q7 puis l'IRF4905 : mis à 1 dès le démarrage, le Pi reste
//   alimenté. Chaque ouverture du port série redémarre le Nano : le Pi est
//   alors coupé environ 2 s (protection lecture seule active : D-09).
// -----------------------------------------------------------------------------

const uint8_t BROCHE_PI = 2;                       // D2 -> Q7 -> IRF4905
const uint8_t LEDS[6] = {3, 5, 6, 9, 10, 11};      // grilles de Q1 à Q6 (J3-1 à 6)
const uint8_t BOUTONS[6] = {A0, A1, A2, A3, A6, A7}; // JP1-1 à JP1-6
const char *NOMS_BOUTONS[6] = {"A0", "A1", "A2", "A3", "A6", "A7"};

const int SEUIL_APPUI = 600;     // sur 1023 : ~3 V ; repos ~0, appui ~1023 si +5V
const int HYSTERESE = 100;
const unsigned long PERIODE_MS = 5;

long vccMv = 5000;               // tension d'alimentation du Nano, mesurée
bool appuye[6];
int maxi[6];                     // valeur maximale pendant l'appui

// Mesure de Vcc par la référence interne de 1,1 V (précision ~10 %).
long mesurerVcc() {
  ADMUX = _BV(REFS0) | _BV(MUX3) | _BV(MUX2) | _BV(MUX1);
  delay(2);
  ADCSRA |= _BV(ADSC);
  while (bit_is_set(ADCSRA, ADSC)) {}
  long lu = ADC;
  return lu > 0 ? 1125300L / lu : 5000;   // 1,1 V * 1023 * 1000
}

long enMv(int valeur) {
  return (long)valeur * vccMv / 1023;
}

void afficherTension(uint8_t i, int valeur) {
  Serial.print(F("JP1-"));
  Serial.print(i + 1);
  Serial.print(F(" ("));
  Serial.print(NOMS_BOUTONS[i]);
  Serial.print(F(") : "));
  Serial.print(valeur);
  Serial.print(F("/1023 = "));
  Serial.print(enMv(valeur));
  Serial.print(F(" mV"));
}

void aide() {
  Serial.println(F("--- SpotySalon diag-boutons v1.2 #cNumaProd ---"));
  Serial.print(F("Vcc du Nano : "));
  Serial.print(vccMv);
  Serial.println(F(" mV (référence interne, ~10 %)"));
  Serial.println(F("Appuyer sur chaque bouton de la face avant."));
  Serial.println(F("1..6 : allume la seule LED n   0 : tout éteint   a : tout allumé"));
  Serial.println(F("v : tensions des 6 lignes      h : cette aide"));
}

void allumerSeule(int n) {        // n de 1 à 6, 0 = aucune, 7 = toutes
  for (uint8_t i = 0; i < 6; i++) {
    digitalWrite(LEDS[i], (n == 7 || n == i + 1) ? HIGH : LOW);
  }
  if (n == 0) {
    Serial.println(F("LED : toutes éteintes"));
  } else if (n == 7) {
    Serial.println(F("LED : toutes allumées"));
  } else {
    Serial.print(F("LED : seule la LED "));
    Serial.print(n);
    Serial.print(F(" (D"));
    Serial.print(LEDS[n - 1]);
    Serial.print(F(", J3-"));
    Serial.print(n);
    Serial.println(F(") est allumée"));
  }
}

void setup() {
  pinMode(BROCHE_PI, OUTPUT);
  digitalWrite(BROCHE_PI, HIGH);          // le Pi d'abord
  for (uint8_t i = 0; i < 6; i++) {
    pinMode(LEDS[i], OUTPUT);
    digitalWrite(LEDS[i], LOW);
    appuye[i] = false;
    maxi[i] = 0;
  }
  Serial.begin(115200);
  vccMv = mesurerVcc();
  analogRead(A0);                         // remet la référence sur Vcc
  aide();
}

void loop() {
  for (uint8_t i = 0; i < 6; i++) {
    int v = analogRead(BOUTONS[i]);
    if (!appuye[i] && v >= SEUIL_APPUI) {
      appuye[i] = true;
      maxi[i] = v;
    } else if (appuye[i]) {
      if (v > maxi[i]) maxi[i] = v;
      if (v < SEUIL_APPUI - HYSTERESE) {
        appuye[i] = false;
        Serial.print(F("APPUI  "));
        afficherTension(i, maxi[i]);
        Serial.println();
      }
    }
  }

  while (Serial.available()) {
    char c = Serial.read();
    if (c >= '0' && c <= '6') {
      allumerSeule(c - '0');
    } else if (c == 'a') {
      allumerSeule(7);
    } else if (c == 'v') {
      for (uint8_t i = 0; i < 6; i++) {
        afficherTension(i, analogRead(BOUTONS[i]));
        Serial.println();
      }
    } else if (c == 'h') {
      aide();
    }
  }
  delay(PERIODE_MS);
}
