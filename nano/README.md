# Programme de l'Arduino Nano (T16, D-10)

`spotysalon-nano/spotysalon-nano.ino` : programme permanent du Nano de la
carte d'interface, téléversé depuis le PC (`docs/codex/05_BUILD_AND_TEST.md`).
`origine/` : image du programme d'origine (Nano 168), pour le retour arrière.

## Rôle

Le Nano alimente le Pi à la fin du chenillard, environ 3 s après la mise
sous tension (v1.2 : alimenté dès la première instruction, le Nano restait
bloqué), et affiche l'état sur les LED
des boutons. Il ne lit aucun bouton : le Pi lit M/A et tient seul l'état
veille / marche (G2) ; il l'envoie au Nano par la ligne de BP1.

| État du Nano | Entrée | LED |
|---|---|---|
| chenillard | mise sous tension | tête qui va de M/A à BP5 puis revient (160 ms par pas), chaque LED s'éteignant en fondu en 480 ms derrière elle ; puis 400 ms éteintes, le Pi étant alimenté au milieu (v1.6) |
| attente du Pi | fin du chenillard ; aucune trame valide depuis 7 s | M/A respire ; vague douce sur BP1 à BP5 : chaque LED respire en 3 s, 0,4 s après sa voisine de gauche (v1.9 ; v1.8 : chenillard sur BP1 à BP5 ; v1.6 et v1.7 : chenillard sur les six ; jusqu'à v1.5 : double clignotement de M/A) |
| attente de l'heure | trame `ATTENTE 1` reçue en attente du Pi (D-24 : Pi vivant, heure pas synchronisée ou Spotify pas lancé) | les six LED respirent ensemble, en 3 s, même courbe adoucie que la vague, après un fondu d'une seconde depuis la vague (v1.12, T34) ; aucune trame valide depuis 7 s : retour en attente du Pi |
| fin de l'attente | première trame `ETAT` reçue en attente du Pi ou de l'heure | toutes montent à 100 % en 0,3 s, restent 0,5 s, puis s'éteignent une à une de BP5 vers M/A (120 ms d'écart, fondu de 0,2 s ; v1.6 : de M/A vers BP5) ; ensuite l'état demandé (v1.7) |
| veille | trame `ETAT 0` | M/A respire (4 s), autres éteintes |
| marche | trame `ETAT 1` | toutes au niveau de marche (défaut 50/255 perçu, soit un rapport cyclique de 10/255 comme le programme d'origine), le bouton en surbrillance à 255 |

Index des LED (gauche → droite) : 0 M/A (D11), 1 BP1 (D3), 2 BP2 (D5),
3 BP3 (D6), 4 BP4 (D9), 5 BP5 (D10, en défaut, T21). Le niveau demandé est un niveau perçu,
corrigé pour l'oeil (rapport cyclique = niveau² / 255).

## Ampli Harman Kardon par infrarouge (v1.10, T23, D-13)

Le Nano commande l'ampli du salon par une LED infrarouge sur **D4**, à
travers un transistor (montage : `docs/codex/00_CONTEXT.md` § 2).

![Schéma et câblage de l'émetteur infrarouge](../docs/images/ir_ampli_cablage.svg) Il réagit
aux changements d'état reçus du Pi, sans nouvelle commande sur la liaison :

| Passage | Codes envoyés | Pourquoi |
|---|---|---|
| vers marche (lecture lancée du téléphone ou appui sur M/A) | `C03F` (mise en marche), puis `CE31` (entrée VID3, celle du DAC) à 3 s et à 6 s | l'ampli ignore les ordres pendant sa mise en marche |
| vers veille (appui sur M/A, ou 15 min sans lecture : `facade.py` v1.1, D-14) | `C03F`, puis `9F60` (arrêt) 1 s après | procédure d'arrêt du propriétaire |

Le Nano retient le dernier ordre envoyé (`ampli allumé / éteint`, éteint
après une mise sous tension) et n'envoie que s'il change : la veille du
démarrage (D-12) n'envoie rien ; un retour du Pi après un silence (attente
puis même état) non plus. Un redémarrage du Pi ou de `facade` en marche
ramène le boîtier en veille (D-12), donc éteint l'ampli.

Limite : si l'ampli est éteint à sa télécommande pendant que le boîtier est
en marche, une nouvelle lecture ne le rallume pas (pas de changement
d'état) : deux appuis sur M/A.

Protocole NEC, porteuse 38 kHz produite par le programme (D3, broche
d'émission de la bibliothèque IRremote, allume déjà la LED de BP1) : 9 ms de
porteuse, 4,5 ms de silence, 32 bits poids faible d'abord, constructeur
`80 70`, puis la commande et son complément (`C03F` : `C0`, `3F`) ; chaque
code est envoyé deux fois (108 ms d'écart). Une émission dure environ
170 ms : une trame du Pi reçue au même moment est perdue, puis répétée.

### Liaison filaire vers la prise « Remote IR Input » (v1.11, T31, D-23)

Abandonnée le 20 déc. 2026 (D-27) : l'entrée de l'ampli est hors service.
Le code reste dans le programme (f1 enregistré), sans effet tant que rien
n'est branché sur D7 ; gardé tel quel (propriétaire, 20 déc. 2026).

Chaque code sort aussi sur **D7**, sans porteuse, vers la prise « Remote
IR Input » (repère 3) à l'arrière de l'AVR 235 : D7 → 220 Ω → pointe d'un
jack 3,5 mm, GND → corps. La LED de D4 émet toujours, en même temps.

![Liaison filaire du Nano vers la prise Remote IR Input](../docs/images/ir_filaire.svg)

| Commande | Sortie D7 |
|---|---|
| `f1` (défaut) | 5 V pendant chaque salve, 0 V au repos (montage publié sur l'AVR 320) |
| `f2` | 0 V pendant chaque salve, 5 V au repos (si l'ampli ne réagit pas à `f1`) |
| `f0` | coupée : haute impédance, rien n'est imposé |
| `f` | affiche le réglage (aussi au démarrage et dans `h`) |

Le réglage est gardé en EEPROM (octet 17, non effacé par `z`) : il survit
aux redémarrages, sans téléversement. D7 change d'état hors de la boucle de
porteuse : la fréquence de 38 kHz de D4 n'est pas modifiée.

## Liaison Pi → Nano

Ligne JP1-6 (BP1) : sortie GPIO11 du Pi, entrée analogique A7 du Nano (à
travers la résistance de 10 k du pont). Au repos, le Pi laisse GPIO11 en
entrée (le pont tient la ligne à 0 V) ; il la passe en sortie le temps d'une
trame, puis la rend.

| Niveau lu par le Nano (sur 1023) | Sens |
|---|---|
| moins de 300 | repos (0 V) |
| 300 à 899 | Pi à 3,3 V (environ 650) |
| 900 et plus | appui sur BP1 (+5V) : réception abandonnée |

Codage par durée des impulsions hautes, séparées par 2 ms à 0 V (au plus 6 ms) :

| Symbole | Impulsion haute émise | Acceptée par le Nano |
|---|---|---|
| début | 12 ms | 9 à 16 ms |
| bit 0 | 2 ms | 1 à 4 ms |
| bit 1 | 6 ms | 4 à 8 ms |

Trame : début, puis 24 bits, poids fort d'abord : commande, valeur, CRC-8
(polynôme 0x07, valeur initiale 0, sur commande et valeur). Durée : 60 à
200 ms selon les bits. Une trame invalide est ignorée ; le Pi répète l'état.

| Commande | Valeur |
|---|---|
| `0x01` ETAT | 0 veille, 1 marche ; sert aussi de « Pi vivant », envoyée au moins toutes les 2 s |
| `0x02` NIVEAU | niveau perçu des LED en marche (0 à 255) |
| `0x03` SURBRILLANCE | index du bouton à mettre en avant (0 à 5), 255 = aucun ; prévu pour les radios (T19, T20) |
| `0x04` ATTENTE | 1 : Pi vivant, mais horloge pas encore synchronisée ou librespot pas lancé (D-24) ; envoyée toutes les 2 s par `facade.py` v1.4 à la place de `ETAT`. Depuis v1.12 (T34) : reçue en attente du Pi, elle fait passer en attente de l'heure (les six LED respirent ensemble) ; ailleurs, simple « Pi vivant ». Ignorée jusqu'à v1.11 (la vague continuait) |

Exemples : `ETAT 1` → `01 01 12` ; `ETAT 0` → `01 00 15` ; `ATTENTE 1` →
`04 01 53`.

## Port série (115200 bauds)

Le Nano écrit ses changements d'état (`ETAT …`) et chaque trame reçue
(`TRAME cmd val`, ou `TRAME rejetée (CRC)`). Commandes de test, terminées par
Entrée, traitées comme une trame : `e0`, `e1`, `n<niveau>`, `s<index>`, et
`h` (état courant, ampli compris). Ampli (v1.10) : `a1` (séquence
d'allumage), `a0` (séquence d'extinction), `i<code>` (un code NEC en
hexadécimal, par exemple `ic03f`). Liaison filaire (v1.11) : `f1`, `f2`,
`f0`, `f` (ci-dessus). Attente de l'heure (v1.12) : `t1`, comme la trame
`ATTENTE 1`. Ouvrir le moniteur série de l'IDE redémarre le Nano, donc
coupe le Pi quelques secondes.
