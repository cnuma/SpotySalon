# 06 — Guide d'évolution

Ce qu'il faut savoir avant d'ajouter une fonction : ressources encore
libres, contraintes de chaque sujet prévu, et liste de contrôle. Ce guide ne
décide rien : un choix matériel ou logiciel se fait avec le propriétaire et
s'inscrit dans `docs/codex/02_DECISIONS.md`. Les sujets et leur ordre sont
dans `docs/TODO.md`.

## Ressources libres

### Broches du Pi

Prises (`02_MATERIEL.md`) : GPIO2, 3 (écran), 9, 10, 11, 17, 22, 27
(boutons), 23, 24, 25 (encodeur).

| GPIO | Broche | Fonctions possibles | Remarque |
|---|---|---|---|
| 4 | 7 | usage général | — |
| 5, 6 | 29, 31 | usage général | — |
| 7, 8 | 26, 24 | sélections de SPI0 | SPI0 inutilisable (9, 10, 11 pris) : usage général |
| 12, 13 | 32, 33 | MLI matérielle | — |
| 14, 15 | 8, 10 | port série (UART) | état de la console série sur ce Pi : non relevé |
| 16 | 36 | SPI1, sélection 2 | — |
| 18 | 12 | SPI1, sélection 0 ; MLI ; PCM | — |
| 19, 20, 21 | 35, 38, 40 | SPI1 (MISO, MOSI, horloge) ; PCM | réservées de fait à un écran SPI (T13) |
| 26 | 37 | usage général | — |

GPIO0 et 1 (broches 27, 28) sont réservées à l'EEPROM des cartes
d'extension : à ne pas utiliser. SPI1 a sa sélection 1 sur GPIO17, pris par
M/A : un écran sur SPI1 utilise la sélection 0 (GPIO18) ou 2 (GPIO16).

**À vérifier avant tout câblage (T28) :**

- d'après le schéma de 2022, aucune de ces broches n'est reliée sur la carte
  d'interface. La carte réelle n'a pas été contrôlée, ni la façon d'y
  accéder : la nappe de 40 fils arrive sur la carte d'interface ;
- aucune broche ne doit recevoir plus de 3,3 V (P6).

### Nano

| Ressource | Libre |
|---|---|
| Broches | D7 (encore pilotée par la liaison filaire abandonnée, D-27), D8, D12, D13 (LED de la carte) ; A4, A5 (I2C matériel) |
| Lignes des boutons | A0 à A3 et A6 sont câblées aux boutons et peuvent être lues ; le programme ne les lit pas |
| Mémoire | programme : 7 694 octets sur 14 336 ; RAM : 344 octets sur 1 024 (v1.10) |
| Liaison Pi → Nano | commandes `0x05` et suivantes libres ; `0x03` SURBRILLANCE (D-18) et `0x04` ATTENTE (D-24 ; animation du Nano en v1.12, T34) utilisées par `facade.py` |

Un sens Nano → Pi n'existe pas. S'il est ajouté sur une ligne de bouton, le
Nano ne doit **jamais** forcer 0 V : un appui mettrait le +5V directement
sur sa sortie (D-10).

### Pi

| Ressource | Valeur | Source |
|---|---|---|
| Mémoire vive | 906 Mi au total, environ 760 Mi disponibles en lecture | `00_CONTEXT.md`, 17 et 18 déc. 2026 |
| Processeur | `facade.py` v1.2 environ 7,9 % d'un cœur (8,5 Mo), librespot 0,1 % (31 Mo) | relevés G6 du 18 déc. 2026 (B9 et checkpoint `728a2bf`) |
| `/tmp` (RAM) | 454 Mo au plus, partagés avec le tampon des morceaux | T11 |
| Carte SD | non inscriptible en usage normal (D-09) | — |

## Points d'extension

### Boutons de la face avant

- Fait (T17, D-18) : `facade.py` lit BP2, BP3 et BP4 ; un appui réveille,
  met la LED en surbrillance et s'inscrit dans `/run/spotysalon/bouton`
  (`BOUTON`, `APPUIS`). Une nouvelle action sur un bouton lit ce fichier :
  `APPUIS` qui augmente signale un nouvel appui ; elle ne relit pas les
  broches, dont `facade.py` reste le seul propriétaire (G2).
- BP5 (GPIO27) : à ajouter à `BOUTONS` dans `facade.py` après sa
  réparation (T21), sinon il se déclencherait seul.
- BP1 n'est pas lu tant que sa ligne (GPIO11) porte la liaison vers le Nano
  (D-17).

### Page de réglage

- Fait (T18, D-15, D-16, D-19) : `reglages.py`, fiche dans
  `03_LOGICIEL.md` ; surface inscrite au registre (R10, R11).
- Ajouter un réglage : l'ajouter à `defaut()` et à `valider()` de
  `reglages.py` (contrôlé deux fois : par la page, puis par la copie root)
  et au formulaire ; le service qui s'en sert relit le fichier quand il
  change, comme `facade.py`. `deploy.ps1` ne doit jamais écraser
  `/etc/spotysalon/reglages.json`.
- Stations et volume de la radio sont déjà saisis et enregistrés : le
  lecteur de radios (T20) n'a qu'à les lire.

### Lancer une playlist Spotify par un bouton (T19)

- Librespot n'a aucune commande locale (ni MPRIS, ni D-Bus) : il faut
  probablement passer par l'API web de Spotify, avec un jeton et un compte
  Premium.
- Le jeton est un secret : hors du dépôt (G9), et absent de la carte en
  clair si possible. Le registre des risques est à compléter.

### Radios en direct (T20)

- Décidé (D-17) : Spotify prioritaire (appui radio refusé pendant une
  lecture Spotify ; une lecture lancée du téléphone arrête la radio) ;
  volume de la radio réglé dans la page web.
- Il faut un second lecteur (`mpv` envisagé) : la sortie `hw:1,0` est
  ouverte par librespot et ne se partage pas telle quelle (mélangeur `dmix`
  envisagé, à tester avant tout, P2).
- Une radio qui joue compte comme une lecture pour la veille automatique
  (D-14) et fait passer en marche (D-10, D-13).
- L'écran doit afficher la station : c'est une nouvelle source d'état pour
  `lcd-watcher`, qui doit rester le seul à écrire sur l'écran (P4).
- Le bouton appuyé, sa surbrillance et le réveil existent déjà (D-18) : le
  lecteur de radios lit `/run/spotysalon/bouton`.

### Écran avec pochette (T13)

- SPI1 (GPIO19, 20, 21, sélection sur GPIO18 ou 16), plus des broches libres
  pour DC et RESET.
- Il remplace le LCD : un seul service d'affichage (P4), qui garde les
  comportements des décisions D-08, D-11 et D-12.
- La bibliothèque s'installe protection ouverte.

### Encodeur rotatif

Câblé sur GPIO23, 24, 25, avec un rappel de 10 k vers 3,3 V sur la carte. Il
est désactivé (D-06) faute de commande locale sur librespot : le réactiver
suppose de résoudre le même problème que T19. D-17 prévoit de l'utiliser
plus tard pour le volume de la radio (décision à venir, qui remplacera D-06
en partie).

## Ajouter un fichier sur le Pi

1. Le placer sous `rootfs/`, à son chemin réel, avec l'en-tête obligatoire :
   projet, chemin, version, `#cNumaProd`, journal des modifications
   (`04_DEVELOPMENT_RULES.md`).
2. L'ajouter à la liste `$Fichiers` de `tools/deploy.ps1` : seuls les
   fichiers listés sont déployés.
3. Si c'est un service qui doit redémarrer quand il change, ajouter son cas
   dans `tools/deploy-install.sh` (comme `facade` et `lcd-watcher`).
4. Un service : une unité dans `rootfs/etc/systemd/system/`, `User=cnuma`
   et seulement les groupes nécessaires, `Restart=always` et `RestartSec`.
5. Un état vivant s'écrit dans `/run` (en RAM), jamais sur la carte (G3) ;
   on écrit dans un fichier temporaire puis on le renomme, et il doit être
   lisible par les autres services (P3).
6. Un paquet du système s'installe protection ouverte, et la procédure
   s'écrit dans `05_BUILD_AND_TEST.md` (G11). Pas de `pip install` dans le
   Python du système.

## Liste de contrôle avant fusion

| Point | Règle |
|---|---|
| La lecture n'est jamais coupée ni retardée ; `raspotify.service` n'est pas touché (seules exceptions décidées : attente de l'heure et chien de garde, D-24, D-26) | P2 |
| Nom Spotify Connect, nom d'hôte, noms des services inchangés | G10 |
| Une seule broche, un seul périphérique, un seul propriétaire, inscrit dans `00_CONTEXT.md` § 2 | G2 |
| Aucune broche au-delà de 3,3 V | P6 |
| Aucune écriture fréquente sur la carte SD | G3, D-09 |
| Pas d'attente active longue ; le hook rend la main vite | G1 |
| Charge et mémoire relevées, `get_throttled` à `0x0` | G6 |
| Aucun secret ni aucune adresse dans le dépôt ; nouvelle surface au registre | G9 |
| Contrôles (`check.ps1`), puis vérification de toute la chaîne sur le Pi | G7, AGENTS.md |
| Tests ajoutés au cahier dans le même commit | G13 |
| Décision inscrite ; `00_CONTEXT.md` et **ce référentiel** mis à jour dans le même commit | G12, G14 |
| Version (`VERSION`) et TODO mis à jour à la fusion, avec l'accord du propriétaire | G12 |
