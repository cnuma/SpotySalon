# 04 — Fonctionnement

Comportement du boîtier vu de l'extérieur et ce qui le produit, d'après le
code de `main`. Composants : `03_LOGICIEL.md`. Les durées marquées
« calcul » viennent des constantes des programmes, pas d'une mesure.

## Veille et marche

Deux états, tenus par le Pi seul (`facade.py`, D-10). Le Nano les reçoit et
ne décide rien.

| | Veille | Marche |
|---|---|---|
| Écran | noir, rétroéclairage éteint (D-11) | morceau ou station en cours, ou `SpotiPi - Salon` si rien ne joue (D-08) |
| LED de la face avant | M/A respire (4 s), les autres éteintes | toutes au niveau de marche (niveau perçu 50 sur 255) ; le bouton de la radio en cours en surbrillance |
| Ampli | éteint par le Nano au passage en veille | allumé et mis sur VID3 au passage en marche |
| Musique | Spotify continue si une lecture était en cours : la veille ne coupe pas le son ; une radio s'arrête | — |

| Événement | En veille | En marche |
|---|---|---|
| appui sur M/A | → marche | → veille |
| lecture lancée depuis le téléphone | → marche | rien |
| appui sur BP2, BP3 ou BP4 (D-18, D-28) | → marche, la station du bouton joue | la station du bouton joue (Spotify muet s'il jouait) ; sur la station en cours : radio arrêtée, Spotify de nouveau entendu |
| lecture Spotify relancée depuis le téléphone pendant une radio | — | radio arrêtée, Spotify entendu |
| pause, arrêt, téléphone déconnecté | rien | l'écran passe au repos ; si aucune lecture ne reprend, veille après le délai réglé (D-14, D-19) |
| délai réglé écoulé sans lecture ni radio (15 min par défaut, de 5 à 120 min ou « jamais ») | — | → veille (D-14, D-19) |
| mise sous tension, redémarrage du Pi ou de `facade` | → veille (D-12) | → veille (D-12) |

## Mise sous tension

```mermaid
sequenceDiagram
    participant S as Secteur
    participant N as Nano
    participant P as Pi
    participant E as Écran
    S->>N: alimentation
    Note over N: chenillard (environ 2,2 s)
    N->>P: D2 à 1 : Pi alimenté (environ 2,4 s)
    Note over E: module allumé à la mise sous tension
    Note over N: attente du Pi : M/A respire, vague sur BP1 à BP5
    P->>E: lcd-splash : Demarrage / Systeme...
    P->>N: facade démarre : trames ATTENTE 1 toutes les 2 s
    Note over N: attente de l'heure : les six LED respirent ensemble (v1.12)
    Note over E: lcd-watcher : Attente reseau, Attente heure, Lance Spotify...
    Note over P: heure synchronisée : raspotify démarre (D-24)
    P->>N: librespot lancé : trame ETAT 0
    Note over E: Pret, en veille (2 s), puis écran noir
    Note over N: fin d'attente : toutes à 100 %, extinction vers la gauche
    Note over N: veille : M/A respire, aucun code infrarouge
```

| Étape | Durée | Source |
|---|---|---|
| chenillard (aller-retour M/A → BP5 → M/A, traînée) | environ 2,2 s | calcul : 11 pas de 160 ms + 480 ms |
| Pi alimenté | au milieu d'une pause noire de 400 ms, environ 2,4 s après la mise sous tension | calcul |
| démarrage du Pi jusqu'à la première trame `ETAT` | non mesuré ; dépend du réseau et de la synchronisation de l'heure | — |
| fin d'attente | environ 1,6 s | calcul : 0,3 + 0,5 + 5 × 0,12 + 0,2 s |

La fin du démarrage attend deux conditions (D-24) : heure synchronisée
(`/run/systemd/timesync/synchronized`) et librespot lancé. L'écran montre
ce qui manque, dans l'ordre : route réseau par défaut, heure, Spotify
(D-25). Pendant ce temps, l'appareil n'apparaît pas dans Spotify, et M/A,
BP2 à BP4 et la lecture sont ignorés. Sans internet, l'attente dure
jusqu'au retour du réseau (R13).

Après une mise sous tension, le Nano croit l'ampli éteint : il n'envoie
aucun code, et un ampli resté allumé le reste (test I7). Le splash (version
et commit) n'apparaît qu'au premier passage en marche (D-12).

## Passage en marche

1. Appui sur M/A ou sur BP2 à BP4, ou `STATE=playing` dans `meta.env`
   avec librespot vivant (relu toutes les 0,5 s).
2. `facade.py` écrit `ETAT=marche` et envoie aussitôt la trame `ETAT 1`.
3. `lcd-watcher` rallume l'écran à sa passe suivante (0,5 s au plus) :
   splash 3 s s'il n'a pas encore été vu, puis le morceau ou le repos.
4. Le Nano passe ses LED au niveau de marche et, si son dernier ordre à
   l'ampli était « éteint », lance la séquence d'allumage :

| Temps | Code | Effet |
|---|---|---|
| 0 | `C03F` | mise en marche (pas une bascule : un ampli allumé le reste, test I5) |
| 3 s | `CE31` | entrée VID3 |
| 6 s | `CE31` | entrée VID3, à nouveau : l'ampli ignore les ordres pendant sa mise en marche |

## Passage en veille

1. Appui sur M/A en marche, délai sans lecture écoulé (D-14, D-19), ou
   redémarrage du Pi ou de `facade`.
2. `facade.py` écrit `ETAT=veille`, envoie `ETAT 0` et efface la
   surbrillance.
3. `lcd-watcher` efface l'écran et éteint le rétroéclairage.
4. Le Nano fait respirer M/A et, si l'ampli était allumé par lui, lance la
   séquence d'extinction : `C03F` puis `9F60` (arrêt) 1 s après.

La lecture n'est pas arrêtée : la musique continue de sortir du DAC, ampli
éteint. Pour l'arrêter, mettre en pause depuis le téléphone.

## Radios en direct

Une station par bouton, réglée sur la page (nom, lien MP3). La dernière
source demandée l'emporte (D-28) :

| Situation | Appui sur BP2 | Lecture Spotify relancée du téléphone |
|---|---|---|
| rien ne joue, ou Spotify en pause | France Culture (par exemple) joue | radio arrêtée |
| Spotify joue | Spotify devient muet dans le boîtier (le téléphone l'affiche toujours en lecture), la radio joue | — |
| radio de BP2 en cours | radio arrêtée ; Spotify, s'il jouait en silence, est de nouveau entendu là où il en est | radio arrêtée, Spotify entendu |
| radio de BP3 en cours | BP2 remplace BP3 | radio arrêtée |

- Pour revenir de la radio à Spotify : second appui sur le bouton allumé,
  ou pause puis lecture sur le téléphone. Passer au morceau suivant sans
  pause ne compte pas : la radio continue.
- Écran : nom de la station, `Connexion...`, puis le titre en cours (s'il
  est donné par le flux) ou `En direct`.
- LED : le bouton de la radio en cours en surbrillance ; elle revient au
  niveau des autres environ 3 s après l'arrêt de la radio (calcul).
- Niveau : celui de Spotify réglé au téléphone ; le curseur du téléphone
  règle aussi la radio en cours (D-29).
- Flux indisponible : 3 essais en 15 à 20 s environ (calcul), puis écran
  `BPn : flux` / `indisponible` 3 s. Bouton sans station : `BPn : aucune`
  / `station reglee`.

## Liaison Pi → Nano

Ligne du bouton BP1 (GPIO11 du Pi → A7 du Nano), à travers le pont
10 k / 20 k. Spécification complète : `nano/README.md`.

| Point | Valeur |
|---|---|
| Niveaux lus par le Nano (sur 1023) | repos < 300 ; Pi à 3,3 V : 300 à 899 (environ 650) ; appui sur BP1 : ≥ 900 |
| Codage | durée des impulsions hautes : début 12 ms, bit 0 2 ms, bit 1 6 ms ; 2 ms à 0 V entre deux |
| Trame | début + 24 bits, poids fort d'abord : commande, valeur, CRC-8 (polynôme 0x07) ; 60 à 200 ms |
| Commandes | `0x01` ETAT (0 veille, 1 marche) ; `0x02` NIVEAU (0 à 255) ; `0x03` SURBRILLANCE (0 à 5, 255 aucune) ; `0x04` ATTENTE (1 : Pi vivant, démarrage pas fini, D-24 ; le Nano passe de la vague à la respiration commune des six LED, v1.12) |
| Rythme | pendant l'attente du démarrage, ATTENTE toutes les 2 s à la place d'ETAT ; ensuite ETAT à chaque changement et au moins toutes les 2 s ; NIVEAU et SURBRILLANCE toutes les 30 s, SURBRILLANCE aussi à chaque appui sur BP2 à BP4 et au retour en veille |
| Pertes | trame invalide, appui sur BP1 ou émission infrarouge en cours : trame ignorée, l'état revient au plus 2 s plus tard |
| Silence | 7 s sans trame valide : le Nano repasse en « attente du Pi » (M/A respire, vague) sans toucher à l'ampli |

Le Pi ne laisse GPIO11 en sortie que le temps d'une trame : le reste du
temps, le pont tient la ligne à 0 V et BP1 reste un bouton utilisable.

## Cas particuliers

| Situation | Ce qui se passe |
|---|---|
| Redémarrage du Pi (`sudo reboot`), Nano alimenté | Nano en attente après 7 s de silence ; au retour de `facade`, veille ; si l'ampli était allumé, le Nano l'éteint (D-13) |
| Redémarrage de `facade` en marche | `ETAT 0` en moins de 7 s : veille, ampli éteint (test I9) ; musique non coupée ; pas de nouvel écran de démarrage, le Pi étant déjà prêt (D-25) |
| Pas d'internet ou heure non synchronisée à la mise sous tension | attente sans limite : écran `Attente reseau` ou `Attente heure`, les six LED du Nano respirent ensemble, boutons sans effet, appareil absent de Spotify ; reprise seule au retour du réseau (D-24, R13) |
| Liaison Spotify perdue, librespot vivant | relance de raspotify par le chien de garde, 1 à 3 min environ après la panne (calcul) ; lecture à relancer depuis le téléphone (D-24, D-26) ; 3 relances par heure au plus |
| Redémarrage de Raspotify | coupure de la lecture ; le hook voit un nouveau numéro de processus librespot, l'ancien état est considéré arrêté ; écran au repos ; le boîtier garde son état |
| librespot disparu sans événement | l'écran et `facade.py` vérifient `/proc/<pid>` : écran au repos, aucune entrée en marche |
| Ampli éteint à sa télécommande, boîtier en marche | pas de changement d'état : une nouvelle lecture ne le rallume pas ; deux appuis sur M/A |
| Ampli rallumé à sa télécommande, boîtier en veille | rien : le Nano ne l'éteindra qu'au prochain passage en veille après une marche |
| Coupure du secteur | Pi coupé net, sans arrêt du système (D-09 protège la carte SD) ; au retour, mise sous tension normale, en veille, aucun code infrarouge |
| Redémarrage du Nano (téléversement, port série avec DTR) | Pi coupé quelques secondes puis redémarré (R9) |
| Appui sur BP1 | la trame en cours est abandonnée ; aucun autre effet : BP1 n'est pas lu (D-17) |
| BP5 | ligne parasitée (T21) : sans effet, personne ne la lit |
| Radio en cours, `radio.service` arrêté ou planté | radio coupée ; Spotify remis audible au redémarrage du service (3 s) |
| Radio en cours, coupure d'internet | 3 essais, puis `flux indisponible` ; rien ne rejoue seul au retour du réseau |
| Appui très bref sur BP2 à BP4 pendant une trame | peut être manqué : les boutons ne sont pas lus pendant l'envoi (60 à 200 ms toutes les 2 s) |
| Nano redémarré, boîtier en marche | surbrillance perdue, rappelée au plus 30 s plus tard |
| Playlist « DJ » de Spotify | la lecture s'arrête au changement de morceau avec librespot 0.8.0 (T22, `09_PIEGES.md`) |
