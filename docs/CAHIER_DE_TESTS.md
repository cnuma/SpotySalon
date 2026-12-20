# Cahier de tests — SpotySalon

Tous les tests lancés et pas encore confirmés, en un seul endroit (G13). Chaque
ligne se coche **OK** ou **KO** avec sa date ; en cas de KO, noter ce qui a été
vu (et l'heure, pour retrouver les journaux).

- **Ordre :** d'abord les tests qui bloquent une fusion ; les autres quand
  l'occasion se présente.
- **Codes (G13) :** une lettre par fonction, puis un numéro. Un code n'est jamais
  réattribué : un test retiré est barré, un test ajouté prend le numéro suivant.
- **Colonne « Bloque la fusion de » :** la branche que ce test doit valider avant
  sa fusion dans `main` ; « (fusionnée) » une fois fusionnée ; « — » sinon.
- **Rapport :** donner les codes KO (par exemple « A3 KO : … ») ; les tests non
  faits restent vides.

## A — Affichage LCD (chaîne hook → watcher)

| Code | Action | Attendu | Bloque la fusion de | OK / KO, date |
|---|---|---|---|---|
| A1 | Lancer un morceau depuis le téléphone | Ligne 2 : `Artiste - Titre` qui défile | `fix/lcd-remise-en-service` (fusionnée) | OK 17 déc. 2026 |
| A2 | Laisser jouer, comparer au téléphone | Ligne 1 : ▶ et temps restant qui décroît, cohérent avec le téléphone | `fix/lcd-remise-en-service` (fusionnée) | OK 17 déc. 2026 |
| A3 | Changer le volume depuis le téléphone | `Vol:` suit en moins d'une seconde | `fix/lcd-remise-en-service` (fusionnée) | OK 17 déc. 2026 |
| A4 | Changer le volume pendant la lecture, puis comparer le temps restant au téléphone | Le temps restant ne recule pas (défaut de la v1.3) | `fix/lcd-remise-en-service` (fusionnée) | OK 17 déc. 2026 |
| A5 | Pause, attendre 30 s, reprise | Icône pause, temps figé ; à la reprise ▶, temps juste | `fix/lcd-remise-en-service` (fusionnée) | OK 17 déc. 2026 |
| A6 | Avance rapide (curseur) dans le morceau | Temps restant recalé sur le téléphone | `fix/lcd-remise-en-service` (fusionnée) | OK 17 déc. 2026 |
| A7 | Morceau suivant, en lecture puis en pause | Titre changé ; temps restant = durée complète du nouveau morceau ; en pause, l'icône reste pause | `fix/lcd-remise-en-service` (fusionnée) | OK 17 déc. 2026 |
| A8 | `sudo reboot`, puis lancer un morceau | Splash 3 s, puis affichage normal dès le premier morceau ; `ls -ld /run/librespot` en `drwxr-xr-x` | `fix/lcd-remise-en-service` (fusionnée) | OK 17 déc. 2026 : affichage normal au premier morceau, `drwxr-xr-x` ; le splash montre `v1.4` et une date 2025 (`/etc/cnuma-release` écrit à la main, T04) |
| A9 | `sudo systemctl restart raspotify` en cours de lecture, relancer | Affichage repris, `meta.env` toujours lisible par `cnuma` | `fix/lcd-remise-en-service` (fusionnée) | OK 17 déc. 2026 : affichage et compteurs justes à la relance, `meta.env` lisible par `cnuma` ; pendant l'arrêt, l'écran décompte jusqu'à `-0:00` (librespot arrêté n'envoie pas `stopped`, défaut suivi en T12, ne bloque pas) |
| A10 | `systemctl is-enabled lcd-daemon` ; `systemctl is-active lcd-watcher` | `disabled` ; `active` | `fix/lcd-remise-en-service` (fusionnée) | OK 17 déc. 2026 |
| A11 | `sudo reboot`, sans lancer de morceau | Après le splash : `SpotiPi - Salon` sur la ligne 1, ligne 2 vide, écran allumé | `fix/lcd-ecran-repos` (fusionnée) | OK 17 déc. 2026 |
| A12 | En lecture sur le Pi, passer la sortie sur le téléphone | En 1 à 2 s : `SpotiPi - Salon` seul, plus de défilement ni de décompte | `fix/lcd-ecran-repos` (fusionnée) | OK 17 déc. 2026 |
| A13 | Puis repasser la sortie sur `SpotiPi - Salon` et lancer la lecture | Morceau, volume et temps restant réaffichés, justes | `fix/lcd-ecran-repos` (fusionnée) | OK 17 déc. 2026 |
| A14 | `sudo systemctl restart raspotify` en cours de lecture | `SpotiPi - Salon` seul dès l'arrêt (plus de décompte jusqu'à `-0:00`) ; après relance depuis le téléphone, affichage normal | `fix/lcd-ecran-repos` (fusionnée) | OK 17 déc. 2026 |
| A15 | Pause 2 min | Le morceau reste affiché avec l'icône pause (pas d'écran de repos) | `fix/lcd-ecran-repos` (fusionnée) | OK 17 déc. 2026 |
| A16 | `tail -n 12 /run/librespot/nowplaying.txt` ; `grep LIBRESPOT_PID /run/librespot/meta.env` | Lignes `ppid=… comm=librespot` ; `LIBRESPOT_PID=` suivi d'un nombre | `fix/lcd-ecran-repos` (fusionnée) | OK 17 déc. 2026 |

## C — Encodeur

| Code | Action | Attendu | Bloque la fusion de | OK / KO, date |
|---|---|---|---|---|
| C1 | `sudo bash tools/pi/find-encoder-pins.sh 30`, tourner dans les deux sens puis appuyer | Deux GPIO alternent en tournant, un troisième change à l'appui | — | OK 17 déc. 2026 : GPIO23/24 en rotation, GPIO25 à l'appui |
| C2 | Vérifier la broche « + » du module encodeur (s'il en a une) | Reliée au 3,3 V ou absente, jamais au 5 V (P6) ; recommandé tant que le module reste câblé, même inactif (D-06) | — | |

## D — Déploiement (outils du PC)

| Code | Action | Attendu | Bloque la fusion de | OK / KO, date |
|---|---|---|---|---|
| D1 | Sur le PC : `powershell -ExecutionPolicy Bypass -File tools\check.ps1` | Tous les contrôles OK, `CONTROLES : OK` | `chore/outils` (fusionnée) | OK 17 déc. 2026 |
| D2 | Sur le PC : `tools\deploy.ps1 -Hote <HOTE_PI>` (musique en cours) | `installé` pour le splash, `inchangé` pour le reste, `OK sha256` partout, `RESULTAT SUR LE PI : OK` ; la musique ne s'arrête pas | `chore/outils` (fusionnée) | OK 17 déc. 2026 |
| D3 | Relancer D2 aussitôt | Tout `inchangé`, `OK sha256` partout, `lcd-watcher` non redémarré | `chore/outils` (fusionnée) | OK 17 déc. 2026 |
| D4 | `tools\deploy.ps1 -Hote <HOTE_PI> -Verifier` | `OK sha256` pour les 5 fichiers, `RESULTAT SUR LE PI : OK` | `chore/outils` (fusionnée) | OK 17 déc. 2026 |
| D5 | `sudo reboot` | Splash : ligne 2 `v1.6.0` suivi du commit déployé (7 caractères), sans `*` si tout était commité | `chore/outils` (fusionnée) | OK 17 déc. 2026 |
| D6 | Sur le Pi : `ls /var/backups/spotysalon/` | Un dossier par déploiement qui a remplacé un fichier (D2 : `lcd-splash.py` v1.0) | `chore/outils` (fusionnée) | OK 17 déc. 2026 |

## E — Alimentation

| Code | Action | Attendu | Bloque la fusion de | OK / KO, date |
|---|---|---|---|---|
| E1 | `vcgencmd get_throttled`, `measure_volts core`, `dmesg \| grep -i voltage` au repos | `0x0`, aucun message de sous-tension | — | OK 17 déc. 2026 (`0x0`, 1,2563 V, aucun message) |
| E2 | Même contrôle après plusieurs jours avec de la lecture | `0x0` | — | point de départ 20 déc. 2026 (`0x0` à 1 min, `00_CONTEXT.md` § 2) |
| E3 | Après le réglage du bloc à 5,18 V (17 déc. 2026) : `sudo reboot`, puis `vcgencmd get_throttled` ; `sudo journalctl -k -b \| grep -i voltage` | `0x0`, aucun `Undervoltage detected!` au démarrage | — | OK 17 déc. 2026 (`0x0`, 1,2688 V, aucun message) |

## S — Système

| Code | Action | Attendu | Bloque la fusion de | OK / KO, date |
|---|---|---|---|---|
| S1 | Après la procédure T11 et le redémarrage : `findmnt /tmp` ; `systemctl is-enabled tmp.mount` | `/tmp tmpfs tmpfs rw,nosuid,nodev,…` ; `enabled` | `chore/tmp-ram` | OK 17 déc. 2026 |
| S2 | `sha256sum /etc/systemd/system/tmp.mount /usr/share/systemd/tmp.mount` | Les deux à `928489145e867100a25ef01576b4a79cdc2ba11e41bdf3c162f00dd3720b9d8b` : identiques à `rootfs/` (P1) et à l'original de systemd | `chore/tmp-ram` | OK 17 déc. 2026 |
| S3 | Après le redémarrage : splash, écran de repos, puis lancer un morceau | Comme A11 puis A1 : `SpotiPi - Salon`, puis morceau, volume et temps restant ; musique normale | `chore/tmp-ram` | OK 17 déc. 2026 (retour du propriétaire) |
| S4 | Pendant la lecture : `df -h /tmp` ; `sudo sh -c 'ls -la /tmp/systemd-private-*raspotify*/tmp'` (le motif `*` doit être développé par root : les dossiers privés sont fermés à `cnuma`) | `/tmp` en `tmpfs` ; le `/tmp` privé de Raspotify est dans ce tmpfs | `chore/tmp-ram` | OK 17 déc. 2026 (dossier privé vide à la lecture, 7,1 Mo occupés dans le tmpfs) |
| S5 | Passer au morceau suivant plusieurs fois, puis `df -h /tmp` | Occupation qui reste modeste (pas d'accumulation sans fin) | `chore/tmp-ram` | OK 17 déc. 2026 (7,1 Mo puis 6,8 Mo après plusieurs morceaux) |
| S6 | Après l'activation (T15) : `findmnt -n -o FSTYPE /` ; `sudo raspi-config nonint get_overlay_now` ; `sudo raspi-config nonint get_bootro_now` ; `cat /proc/swaps` | `overlay` ; `0` ; `0` ; aucun fichier d'échange | `feature/sd-lecture-seule` | OK 17 déc. 2026 |
| S7 | Musique en cours : `sudo bash /tmp/audit-ecritures-sd.sh 15` | 0 Ko écrit sur la carte | `feature/sd-lecture-seule` | OK 17 déc. 2026 (0 Ko en 15 min) |
| S8 | Après le redémarrage : splash, écran de repos, lancer un morceau, changer le volume | Comme A11, A1 et A3 ; musique normale | `feature/sd-lecture-seule` | OK 17 déc. 2026 (retour du propriétaire) |
| S9 | Protection active : `tools\deploy.ps1 -Hote <HOTE_PI>` | `INSTALLATION REFUSÉE`, `RÉSULTAT : KO`, rien d'installé, `/etc/cnuma-release` inchangé | `feature/sd-lecture-seule` | OK 17 déc. 2026 |
| S10 | Couper l'alimentation par le Nano en pleine lecture, puis rallumer | Le Pi redémarre normalement ; musique et écran comme S8 | `feature/sd-lecture-seule` | OK 17 déc. 2026 (retour du propriétaire) |
| S11 | Cycle de mise à jour : ouvrir l'écriture, redémarrer, `deploy.ps1`, refermer, redémarrer | Déploiement OK protection inactive ; S6 de nouveau OK ensuite ; splash avec la nouvelle version | `feature/sd-lecture-seule` (fusionnée avant correction) | OK 17 déc. 2026 au 2ᵉ essai, depuis `main` `070f886` : `/etc/cnuma-release` en `v1.9.0 070f886`, S6 de nouveau OK (splash non rapporté) ; partition de démarrage restée en lecture seule (`disable_bootro` refusé sous la surcouche, procédure corrigée) ; 1er essai KO : splash `v1.7.0 63939da`, `/etc/cnuma-release` non réécrit |

## F — Face avant : veille / marche, Nano (T16, D-10 à D-12)

| Code | Action | Attendu | Bloque la fusion de | OK / KO, date |
|---|---|---|---|---|
| F1 | Sur le PC : `python tools/test_facade.py . <dossier temporaire>` | `RESULTAT OK` (14 contrôles : CRC, rebond, M/A, lecture, état renvoyé) | `feature/nano-veille` | OK 18 déc. 2026 (PC) |
| F2 | Câble USB du Nano débranché : couper le secteur 10 s, remettre | Chenillard en fondu sans appui sur reset, puis le Pi démarre (LED rouge) | `feature/nano-veille` | KO 18 déc. 2026 (v1.1 : Nano figé jusqu'au reset, sur le 168 comme sur les clones 328) ; OK 18 déc. 2026 (v1.2, Pi alimenté après le chenillard, mais chenillard joué deux fois) ; KO 18 déc. 2026 (v1.3, mise sous tension progressive : chenillard en boucle) ; OK 18 déc. 2026 (v1.4 : un seul chenillard, un seul redémarrage enregistré en EEPROM, le Pi démarre ; v1.5 ne change que l'ordre des LED) |
| F3 | Suite de F2, sans rien toucher | Rétroéclairage du LCD allumé quelques secondes au plus, puis écran noir ; pas de splash ; LED M/A : double clignotement puis respiration (veille) ; depuis le Nano v1.6, voir F13 | `feature/nano-veille` | Écran OK 18 déc. 2026 (allumé pendant le démarrage du Pi, puis noir) ; LED KO avec v1.2 à v1.4 (LED de M/A inversée avec celle de BP5) ; OK 18 déc. 2026 avec v1.5 (chenillard depuis M/A, M/A qui respire), constaté après un téléversement, à refaire câble USB débranché ; refait câble USB débranché par F13, OK 18 déc. 2026 |
| F4 | Appui sur M/A | Splash 3 s (`#cNumaProd`, version et commit), puis `SpotiPi - Salon` ; toutes les LED allumées à niveau réduit | `feature/nano-veille` | OK 18 déc. 2026 |
| F5 | Appui sur M/A, musique en cours | Écran noir, LED M/A qui respire, autres éteintes ; la musique continue | `feature/nano-veille` | OK 18 déc. 2026 (M/A qui respire : v1.5) |
| F6 | En veille, lancer un morceau depuis le téléphone | Réveil : affichage du morceau, sans splash (déjà vu depuis la mise sous tension), LED à niveau réduit | `feature/nano-veille` | OK 18 déc. 2026 (bascule du son du téléphone vers le boîtier : réveil et lecture) |
| F7 | En lecture, M/A (veille), puis pause et reprise depuis le téléphone | Reste noir pendant la lecture ; réveil à la reprise | `feature/nano-veille` | OK 18 déc. 2026 (retour du propriétaire) |
| F8 | Appuis sur BP1 (ligne de la liaison), en veille puis en marche | Aucun effet sur les LED ni sur l'état | `feature/nano-veille` | OK 18 déc. 2026 (retour du propriétaire) |
| F9 | `sudo systemctl stop facade` en pleine lecture, attendre 10 s, puis `sudo systemctl start facade` | Musique jamais coupée ; LED M/A en double clignotement après 7 s environ (Nano v1.6 : voir F14) ; au redémarrage, veille (ou marche si la lecture continue) | `feature/nano-veille` | OK 18 déc. 2026 (retour du propriétaire) |
| F10 | `sudo reboot` (le Nano reste alimenté) | Le Pi redémarre en veille, écran noir ; LED : double clignotement pendant le démarrage, puis respiration (Nano v1.6 : chenillard puis fin propre) | `feature/nano-veille` | OK 18 déc. 2026 (retour du propriétaire) |
| F11 | `systemctl is-enabled facade lcd-splash` ; `journalctl -u facade -b --no-pager -n 30` | `enabled` deux fois ; aucune ligne `erreur` | `feature/nano-veille` | OK 18 déc. 2026 (retour du propriétaire) |
| F12 | Pendant la lecture : `top -b -n 3 -d 2 \| grep -E 'python3\|librespot'` (G6) | Charge de `facade.py` notée au checkpoint ; aucune coupure du son | `feature/nano-veille` | OK 18 déc. 2026 (retour du propriétaire) ; `top` du 18 déc. 2026 : un seul `python3` (PID 501, 8 Mo, 0 à 14 % du processeur), service non identifié, aucun `librespot` listé : à compléter (G6) |
| F13 | Nano v1.9, câble USB débranché : couper le secteur 10 s, remettre | Chenillard (un aller-retour), bref noir, Pi qui démarre, pendant tout le démarrage du Pi, M/A qui respire sans à-coup et vague douce sur BP1 à BP5 ; puis toutes les LED à 100 %, extinction une à une de BP5 vers M/A (vers la gauche), puis M/A qui respire ; un seul démarrage du Pi | `feature/nano-veille` | OK 18 déc. 2026 (retour du propriétaire) |
| F14 | Nano v1.9 : `sudo systemctl stop facade`, attendre 10 s, `sudo systemctl start facade` | Après 7 s environ, M/A qui respire et vague douce sur BP1 à BP5 ; au redémarrage de `facade`, fin propre (toutes à 100 %, extinction vers la gauche), puis l'état (veille : M/A respire ; marche : LED à niveau réduit) ; musique jamais coupée | `feature/nano-veille` | OK 18 déc. 2026 (retour du propriétaire) |

## I — Ampli par infrarouge (T23, D-13)

Nano v1.10 téléversé (`05_BUILD_AND_TEST.md`, câble USB débranché ensuite),
LED montée sur D4 et tournée vers la fenêtre infrarouge de l'ampli. Le Pi
n'est pas modifié.

| Code | Action | Attendu | Bloque la fusion de | OK / KO, date |
|---|---|---|---|---|
| I1 | Sur le PC : compilation pour l'ATmega168 (`05_BUILD_AND_TEST.md`) | Sans erreur ; 7 694 octets de programme, 344 de mémoire vive | `feature/ir-ampli` | OK 18 déc. 2026 (PC) |
| I2 | Boîtier en marche : regarder la LED avec la caméra d'un téléphone (souvent la caméra avant ; celle de l'iPhone arrière filtre l'infrarouge) et appuyer sur M/A | La LED clignote brièvement (violet à l'écran) | `feature/ir-ampli` | OK 18 déc. 2026, par I4 (l'ampli réagit) : la caméra du téléphone du propriétaire ne voit pas les salves, trop brèves |
| I3 | Ampli éteint, boîtier en veille : lancer une lecture sur `SpotiPi - Salon` | L'ampli s'allume, passe sur VID3 dans les 6 s, musique entendue ; noter le délai | `feature/ir-ampli` | OK 18 déc. 2026 (retour du propriétaire) ; délai non relevé |
| I4 | Ampli éteint, boîtier en veille : appui sur M/A | Comme I3 (ampli allumé sur VID3) | `feature/ir-ampli` | OK 18 déc. 2026 (retour du propriétaire) : l'ampli s'allume et passe sur VID3 |
| I5 | Ampli allumé sur une autre entrée, boîtier en veille : lancer une lecture | L'ampli **reste allumé** (`C03F` n'est pas une bascule) et passe sur VID3 | `feature/ir-ampli` | OK 18 déc. 2026 (retour du propriétaire) |
| I6 | Boîtier en marche, ampli allumé : appui sur M/A | Boîtier en veille, l'ampli s'éteint | `feature/ir-ampli` | OK 18 déc. 2026 (retour du propriétaire) |
| I7 | Ampli allumé : couper le secteur du boîtier 10 s, remettre | Démarrage normal (F13), boîtier en veille, **aucun code envoyé** : l'ampli reste allumé | `feature/ir-ampli` | OK 18 déc. 2026 (retour du propriétaire) |
| I8 | En marche : pause, reprise, changement de morceau, avance rapide | Aucun code envoyé, ampli inchangé, musique jamais coupée (P2) | `feature/ir-ampli` | OK 18 déc. 2026 (retour du propriétaire) |
| I9 | En marche, ampli allumé : `sudo systemctl restart facade` | Boîtier en veille (D-12), l'ampli s'éteint (conséquence de D-13) ; musique non coupée par le Pi | `feature/ir-ampli` | OK 18 déc. 2026 (retour du propriétaire) |
| I10 | T30, seconde diode D1′ montée (R1′ 68 Ω), boîtier hors tension : continuité de chaque branche ; sous tension, bout libre de R2 au +5V 10 s au plus | Environ 3,6 V aux bornes de R1 **et** de R1′ (environ 53 mA chacune) ; noter les deux valeurs dans `00_CONTEXT.md` § 2 | `docs/ir-deux-diodes` | |
| I11 | T30 : refaire I4 puis I6, D1 masquée (main devant la face avant), puis D1′ seule visible | L'ampli s'allume sur VID3 puis s'éteint ; boîtier inchangé par ailleurs | `docs/ir-deux-diodes` || OK le 20 déc. 2026 (retour du propriétaire : seconde LED posée, l'ampli obéit « plutôt très bien ») |

## L — Liaison filaire vers l'ampli (T31, D-23)

Nano v1.11 téléversé (`05_BUILD_AND_TEST.md`, câble USB débranché ensuite
sauf pour L2), fil D7 → 220 Ω → pointe d'une fiche jack 3,5 mm, GND → corps
(`docs/images/ir_filaire.svg`). La LED de D4 reste en place.

| Code | Action | Attendu | Bloque la fusion de | OK / KO, date |
|---|---|---|---|---|
| L0 | Sur le PC : compilation pour l'ATmega168 (`05_BUILD_AND_TEST.md`) ; boucle de la porteuse au désassemblage | Sans erreur ni avertissement ; 8 128 octets de programme, 349 de mémoire vive ; boucle de `salveIr` toujours à 28 cycles (porteuse inchangée) | `feature/ir-filaire` | OK 19 déc. 2026 (PC) |
| L1 | Fiche branchée dans « Remote IR Input » (repère 3), boîtier en veille : télécommande d'origine (volume, mise en marche) | L'ampli obéit à sa télécommande : le capteur de façade reste actif | `feature/ir-filaire` | |
| L2 | Port série ouvert (le Pi redémarre, R9) : `f` puis `a1`, `a0` ; LED D1 masquée (carton sur la LED du boîtier) | Journal `FILAIRE D7 5 V pendant les salves (f1)` ; l'ampli s'allume sur VID3 puis s'éteint par le fil seul. Sinon `f2` puis `a1`, `a0` ; noter le sens retenu | `feature/ir-filaire` || KO avec f1 le 20 déc. 2026 (retour du propriétaire : LED D4 masquée, jack dans « Remote IR Input », pointe D7 par 220 Ω, corps GND ; l'ampli ne s'allume pas) ; KO aussi avec f2 (même jour) ; capture à l'oscilloscope de la sortie IR OUT d'un lecteur DVD Harman Kardon (référence) : repos 0 V, impulsions à 4,8 V, sans porteuse, trame NEC d'environ 66 ms, soit le format f1 ; capture de D7 en f2 : image inversée, durées identiques ; f1 remis le 20 déc. 2026 ; à refaire en f1, puis IR OUT du DVD branchée directement sur l'ampli pour vérifier son entrée ; f1 KO au rez-de-chaussée, et la sortie IR OUT du DVD branchée directement ne commande pas l'ampli non plus : entrée hors service (20 déc. 2026, D-27) ; L1, L3 à L5 sans objet |
| L3 | D1 masquée, câble USB débranché : refaire I3, I4, I6 et I7 | Mêmes attendus que I3, I4, I6, I7 par le fil seul | `feature/ir-filaire` | |
| L4 | Ampli allumé, musique à faible volume puis volume nul, fiche branchée puis débranchée | Aucun ronflement ni bruit ajouté par la fiche | `feature/ir-filaire` | |
| L5 | Couper le secteur du boîtier 10 s, remettre ; `h` au port série si ouvert | Réglage du sens gardé (f1 ou f2 retenu en L2) ; démarrage normal (F13), aucun code envoyé | `feature/ir-filaire` | |

## V — Veille automatique (T24, D-14)

`facade.py` v1.1 déployé depuis `feature/veille-auto` ; Nano v1.10 et carte
infrarouge en place (T23).

| Code | Action | Attendu | Bloque la fusion de | OK / KO, date |
|---|---|---|---|---|
| V1 | Sur le PC : `python tools/test_facade.py . <dossier temporaire>` (v1.1) | `RESULTAT OK` (23 contrôles, dont 9 pour la veille automatique) | `feature/veille-auto` | OK 18 déc. 2026 (PC) |
| V2 | Délai réduit à 1 min (procédure de `05_BUILD_AND_TEST.md`), lecture en cours puis pause | 1 min après la pause : écran noir, M/A qui respire, l'ampli s'éteint ; `journalctl -u facade` : `veille (1 min sans lecture)` ; puis délai remis à 15 min | — (facultatif : V4 a vérifié le vrai délai) | non fait |
| V3 | Délai de 15 min : une lecture continue de plus de 15 min (album) | Reste en marche, ampli allumé, musique jamais coupée | `feature/veille-auto` || OK 18 déc. 2026 (retour du propriétaire) : lecture depuis 16:39:57, plus de 15 min, aucune veille, musique jamais coupée |
| V4 | Délai de 15 min : mettre en pause, attendre 15 min | Veille, ampli éteint, vers 15 min après la pause | `feature/veille-auto` | OK 18 déc. 2026 (retour du propriétaire) : ampli et écran coupés après 15 min de pause |
| V5 | Après V4 : relancer la lecture depuis le téléphone | Marche, ampli rallumé sur VID3, musique | `feature/veille-auto` || OK 18 déc. 2026 (retour du propriétaire) : relance après une veille automatique, ampli rallumé sur VID3 |
| V6 | Délai de 15 min : appui sur M/A sans lancer de lecture, attendre 15 min | Veille, ampli éteint | `feature/veille-auto` | OK 18 déc. 2026 **sur PC seulement**, accepté par le propriétaire : cas « M/A sans lecture depuis 15 min : veille » de `tools/test_facade.py` (V1) ; à observer sur le Pi à l'usage ; OK 18 déc. 2026 **sur le Pi** (retour du propriétaire) |

## B — Boutons radio BP2 à BP4 (T17, D-18)

`facade.py` v1.2 depuis `feature/boutons`. Lecture du journal :
`journalctl -u facade -b --no-pager -n 30` ; dernier appui :
`cat /run/spotysalon/bouton`.

| Code | Action | Attendu | Bloque la fusion de | OK / KO, date |
|---|---|---|---|---|
| B1 | Sur le PC : `python tools/test_facade.py . <dossier temporaire>` | `RESULTAT OK` (34 contrôles, dont 11 pour les boutons) | `feature/boutons` (fusionnée) | OK 18 déc. 2026 (PC) ; contre-épreuve : sans remise à zéro du délai par un appui, le contrôle correspondant échoue |
| B2 | Boîtier en veille : appui sur BP2 | Marche : écran, ampli allumé sur VID3, LED de BP2 en surbrillance ; journal `bouton BP2` puis `marche (bouton BP2)` ; fichier `BOUTON=2` | `feature/boutons` (fusionnée) || OK 18 déc. 2026 (retour du propriétaire) |
| B3 | En marche : appui sur BP3, puis sur BP4 | La surbrillance passe sur BP3 puis sur BP4 ; pas de nouveau réveil, ampli inchangé ; `APPUIS` augmente de 1 à chaque appui | `feature/boutons` (fusionnée) || OK 18 déc. 2026 (retour du propriétaire) |
| B4 | Appui maintenu 5 s sur BP2 | Un seul appui compté (`APPUIS` + 1) | `feature/boutons` (fusionnée) || OK 18 déc. 2026 (retour du propriétaire) |
| B5 | Retour en veille par M/A, puis réveil par M/A | En veille : LED de veille seule ; au réveil : aucun bouton en surbrillance | `feature/boutons` (fusionnée) || OK 18 déc. 2026 (retour du propriétaire) |
| B6 | Lecture Spotify en cours : appui sur BP3 | Musique jamais coupée ni interrompue, surbrillance sur BP3 (le refus des radios viendra avec T20) | `feature/boutons` (fusionnée) || OK 18 déc. 2026 (retour du propriétaire) |
| B7 | Appui sur BP1, puis sur BP5 | Aucun effet côté Pi (pas de ligne `bouton` au journal) ; LED inchangées | `feature/boutons` (fusionnée) || OK 18 déc. 2026 (retour du propriétaire) |
| B8 | Réveil par BP2, puis rien pendant 15 min | Veille, ampli éteint, surbrillance effacée (D-14) | — (comme V6, logique vérifiée par B1) | |
| B9 | Pendant une lecture : `ps -o pid,%cpu,rss,etime,args -p "$(systemctl show -p MainPID --value facade)"` (G6) | Charge proche de la v1.1 (6,6 % d'un cœur, 8,5 Mo) | `feature/boutons` (fusionnée) || OK 18 déc. 2026 : 7,9 % d'un cœur en moyenne sur 4 min 33 après le redémarrage, 8,5 Mo (v1.1 : 6,6 % sur 47 min) ; à relire sur une plus longue durée |

## W — Page de réglage (T18, D-15, D-16, D-19)

`reglages.py` v1.0, ses trois unités et `facade.py` v1.3 depuis
`feature/page-web`. Commandes de contrôle : `05_BUILD_AND_TEST.md`, « Page de
réglage ».

| Code | Action | Attendu | Bloque la fusion de | OK / KO, date |
|---|---|---|---|---|
| W1 | Sur le PC : `python tools/test_reglages.py . <dossier temporaire>` | `RESULTAT OK` (39 contrôles : valeurs, page, origine, sauvegarde, carte restée ouverte) | `feature/page-web` (fusionnée) | OK 18 déc. 2026 (PC) ; contre-épreuves : sans contrôle de l'origine, ou sans détection de la carte restée ouverte, la simulation échoue |
| W2 | Sur le PC : `python tools/test_facade.py . <dossier temporaire>` | `RESULTAT OK` (46 contrôles, dont 12 pour le délai lu dans le fichier) | `feature/page-web` (fusionnée) | OK 18 déc. 2026 (PC) |
| W3 | Sur le PC : `deploy.ps1 -Simulation`, puis `install.sh install` dans une racine factice (`ROOT=…`, `SYSTEMCTL=echo`), deux fois | 11 fichiers installés ; `reglages-web` et `reglages-sauver.path` activés et redémarrés, pas `reglages-sauver.service` ; `/etc/spotysalon` non créé ; 2ᵉ passe : rien ne change | `feature/page-web` (fusionnée) | OK 18 déc. 2026 (PC) |
| W4 | Après le déploiement, sur le Pi : `systemctl status reglages-web reglages-sauver.path`, `ss -ltnp \| grep ':80 '` ; `journalctl -u facade -b -n 5` | Les deux actifs ; écoute sur le port 80 (IPv4 et IPv6) ; `facade` : `délai de veille : 15 min` | `feature/page-web` (fusionnée) || OK 18 déc. 2026 : `reglages-web` actif (port 80), `reglages-sauver.path` en attente, `facade` : `délai de veille : 15 min` au démarrage ; écoute vue par la page ouverte depuis le PC (`::ffff:` : IPv4 servi par la prise IPv6) |
| W5 | `http://raspotify.local` depuis le PC, puis depuis le téléphone | Page « SpotySalon : réglages » : 15 min, trois boutons vides, volume 50 | `feature/page-web` (fusionnée) || OK 18 déc. 2026 (retour du propriétaire) : page ouverte depuis le PC et depuis le téléphone |
| W6 | Régler 5 min et une station sur BP2 (par exemple France Inter), Enregistrer | « Enregistrement en cours », puis message vert « enregistré sur la carte (veille : 5 min) » ; `findmnt -n -o OPTIONS /media/root-ro` : `ro,relatime` ; journal de `facade` : `délai de veille : 5 min` | `feature/page-web` (fusionnée) || OK 18 déc. 2026, protection active : message vert « enregistré sur la carte (veille : 5 min) » à 18:22:16, `RESULTAT=OK`, `/media/root-ro` revenu en `ro,relatime`, `facade` : `délai de veille : 5 min` à 18:22:18 |
| W7 | Après W6 : `sudo reboot`, puis rouvrir la page | Valeurs de W6 conservées ; `facade` au démarrage : `délai de veille : 5 min` | `feature/page-web` (fusionnée) || OK 18 déc. 2026 (retour du propriétaire) : délai de 5 min conservé après redémarrage, protection active |
| W8 | Saisir 3 min, ou un lien `ftp://…`, ou un nom sans lien, Enregistrer | Refusé, message en rouge, valeurs précédentes conservées (rien d'écrit) | `feature/page-web` (fusionnée) || OK 18 déc. 2026 (retour du propriétaire) : refus affiché par message, rien de changé |
| W9 | Délai 5 min : lecture puis pause, attendre 5 min | Veille, ampli éteint (D-14 avec le délai réglé) | `feature/page-web` (fusionnée) || OK 18 déc. 2026 (retour du propriétaire) |
| W10 | Cocher « Jamais », Enregistrer ; pause plus de 5 min | `facade` : `délai de veille : jamais` ; reste en marche | `feature/page-web` (fusionnée) || OK 18 déc. 2026 (retour du propriétaire) |
| W11 | Enregistrer pendant une lecture Spotify | Musique jamais coupée (P2) | `feature/page-web` (fusionnée) || OK 18 déc. 2026 (retour du propriétaire) : musique jamais coupée |
| W12 | Remettre 15 min, Enregistrer ; `ps -o pid,%cpu,rss,etime,args -C python3` (G6) | `reglages-web` : charge quasi nulle au repos, quelques Mo | `feature/page-web` (fusionnée) || OK 18 déc. 2026 (retour du propriétaire) ; chiffres de charge non rapportés (G6, à relever) |

## R — Radios en direct (T20, D-17, D-20)

`radio.py` v1.2, `lcd-watcher` v1.8, `facade.py` v1.6, `reglages.py`
v1.5 (fusionnée dans `main` en 1.18.0). Journal : `journalctl -u radio -b --no-pager
-n 30` ; état : `cat /run/spotysalon-radio/etat`.

| Code | Action | Attendu | Bloque la fusion de | OK / KO, date |
|---|---|---|---|---|
| R1 | Sur le PC : `python tools/test_radio.py . <dossier temporaire>` | `RESULTAT OK` (41 contrôles en v1.2 : niveau de Spotify, correction, appuis, Spotify rendu muet puis audible, relance de Spotify, arrêt, veille, volume, échecs, reconnexion) | `feature/radios` | OK 18 déc. 2026 (PC, v1.0) ; OK 20 déc. 2026 (v1.1, D-28) ; contre-épreuves : sans l'arrêt quand Spotify est relancé, les contrôles correspondants échouent |
| R2 | Sur le PC : `python tools/test_watcher.py . <dossier temporaire>` | `RESULTAT OK` (12 contrôles : écran radio, titre qui défile, message 3 s, priorité de Spotify, veille, état périmé) | `feature/radios` | OK 18 déc. 2026 (PC) |
| R3 | Sur le PC : `python tools/test_facade.py` et `python tools/test_reglages.py` (même usage) | `RESULTAT OK` (58 et 57 contrôles, dont radio comptée comme lecture, surbrillance qui suit la radio, liens non MP3 refusés, liens testés par un faux `mpg123`, test automatique `/tester`, serveur multitâche) | `feature/radios` | OK 18 déc. 2026 (PC) |
| R4 | Sur le PC : `deploy.ps1 -Simulation`, puis `install.sh install` dans une racine factice (`ROOT=…`, `SYSTEMCTL=echo`), deux fois | 13 fichiers installés ; `radio.service` activé et `radio` redémarré ; `asound.conf` et `/etc/spotysalon` non touchés ; 2ᵉ passe : rien ne change | `feature/radios` | OK 18 déc. 2026 (PC) |
| R5 | Essai du mélangeur, protection active : `tools/pi/essai-dmix.sh` (`05_BUILD_AND_TEST.md`), étapes A, B, C | A : Spotify normal à travers `dmix` ; B : radio et Spotify entendus ensemble ; C : radio seule, Spotify lancé du téléphone : démarre aussitôt, librespot jamais relancé | `feature/radios` | A et B OK 18 déc. 2026 (retour du propriétaire, librespot 5,7 %, `mpg123` 5,7 % et 6,5 Mo) ; **C non fait** (maison occupée) : couvert par R10 ; repère `t20-essai-dmix` |
| R6 | Installation (`05_BUILD_AND_TEST.md`, « Radios en direct ») : `mpg123`, `asound.conf`, `deploy.ps1`, protection refermée ; `journalctl -u radio -b -n 5` | `radio` actif : `démarré : stations […], volume 50, mélangeur présent` ; Spotify normal après le redémarrage de Raspotify ; `hw_params` : `rate 44100`, `buffer_size 8192` | `feature/radios` |  |
| R7 | Sur la page : BP2 et BP3 en `…-midfi.mp3` (France Culture, France Inter), Enregistrer ; essayer aussi un lien `…-hifi.aac` | MP3 enregistrés ; `.aac` refusé (message « ne lit que le MP3 ») ; journal de `radio` : `réglages relus` | `feature/radios` |  |
| R8 | Boîtier en veille : appui sur BP2 | Réveil, ampli sur VID3 ; écran : nom de la station, « Connexion... » puis « En direct » ; France Culture entendue en quelques secondes | `feature/radios` |  |
| R9 | Radio BP2 en cours : appui sur BP3, puis de nouveau sur BP3 | BP3 : France Inter remplace France Culture ; 2ᵉ appui : silence, écran de repos `SpotiPi - Salon` | `feature/radios` |  |
| R10 | Radio en cours : lancer une lecture Spotify depuis le téléphone | **Spotify démarre aussitôt, sans erreur sur le téléphone** ; radio arrêtée ; écran Spotify ; `journalctl -u raspotify` sans `Device or resource busy`, librespot non relancé (P2) | `feature/radios` | OK le 20 déc. 2026 (propriétaire) |
| R11 | ~~Spotify en lecture : appui sur BP2~~ | ~~Musique jamais interrompue ; écran 3 s « Spotify en cours / radio refusee », puis écran Spotify~~ | ~~`feature/radios`~~ | retiré le 20 déc. 2026 : refus remplacé par D-28 (R25 à R28) |
| R12 | Spotify en pause : appui sur BP2, puis reprise de Spotify au téléphone | Radio jouée ; à la reprise, radio arrêtée et Spotify entendu seul | `feature/radios` |  |
| R13 | Appui sur BP4 (sans station) | Écran 3 s « BP4 : aucune / station reglee », rien ne joue | `feature/radios` |  |
| R14 | ~~Radio en cours : changer le volume de la radio sur la page, Enregistrer~~ | ~~Volume changé quelques secondes après, sans coupure~~ | ~~`feature/radios`~~ | retiré le 20 déc. 2026 : volume de la radio remplacé par le niveau de Spotify et une correction (D-29, R32 à R34) |
| R15 | Délai de veille 5 min : radio pendant 10 min, puis M/A | Pas de veille pendant la radio ; M/A : veille, radio coupée, ampli éteint | `feature/radios` |  |
| R16 | Station au lien faux (par exemple `…-midfi2.mp3`), appui | Environ 3 essais en 15 à 20 s, puis écran « BPn : flux / indisponible », rien ne joue | `feature/radios` |  |
| R17 | Radio en cours : `sudo systemctl restart raspotify`, puis `sudo reboot` | Redémarrage de Raspotify : radio non coupée ; après le redémarrage du Pi : veille, rien ne joue | `feature/radios` |  |
| R18 | Radio en cours 5 min : `ps -o pid,%cpu,rss,etime,args -C mpg123,python3` ; `vcgencmd get_throttled` (G6) | `mpg123` vers 6 % d'un cœur ; `radio.py` quasi nul ; `0x0` | `feature/radios` |  |
| R20 | Premier essai (BP2 et BP3 encore en `…-hifi.aac`) : appuis sur BP2 puis BP3 | Trois essais puis « flux indisponible » | — (constat) | OK 18 déc. 2026 (journal du propriétaire) : `Error opening stream` ×3 par bouton, puis arrêt et message ; reprise de Spotify ensuite sans erreur DAC (aucune radio ne jouait) ; **KO surbrillance** : la LED du bouton restait forte après la reprise de Spotify → D-21, `facade.py` v1.5 |
| R21 | ~~Page : « Tester sur le boîtier » avec BP2 en `…-hifi.aac` puis en `…-midfi.mp3`~~ | ~~`.aac` : refusé (MP3 seulement) ; `.mp3` : « ✓ lisible par le boîtier (MPEG 1.0 L III cbr128 48000 j-s) » ; rien d'enregistré~~ | ~~`feature/radios`~~ | retiré le 20 déc. 2026 : bouton remplacé par le test automatique (R30) |
| R22 | Page : un lien faux (`…-midfi2.mp3`), Enregistrer | Refusé : « BP2 : illisible par le boîtier : … », rien d'enregistré | `feature/radios` | |
| R23 | Page, sur le PC puis le téléphone : « Écouter ici » sur BP2, puis « Arrêter » | Le flux joue sur l'appareil, s'arrête ; aucun son du boîtier | `feature/radios` | |
| R24 | ~~Radio BP2 en cours, puis lecture Spotify lancée du téléphone ; puis BP3 pendant Spotify (refus)~~ | ~~LED de BP2 forte pendant la radio, revenue au niveau normal dans les 3 s après l'arrêt ; BP3 : forte puis normale au bout de 3 s~~ | ~~`feature/radios`~~ | retiré le 20 déc. 2026 : refus remplacé par D-28 (R25 à R28) |
| R25 | Spotify en lecture : appui sur BP2 (D-28) | Spotify n'est plus entendu, France Culture joue ; écran radio ; LED de BP2 forte ; journal `radio` : `Spotify muet` ; le téléphone affiche toujours Spotify en lecture | `feature/radios` | OK le 20 déc. 2026 |
| R26 | Après R25 : second appui sur BP2 | Radio arrêtée, Spotify de nouveau entendu là où il en est ; journal : `Spotify audible` ; écran Spotify | `feature/radios` | OK le 20 déc. 2026 : va-et-vient radio / Spotify par BP2 ; LED revenue au niveau normal au bout de quelques secondes (délai de 3 s, D-21) |
| R27 | Après R25 : sur le téléphone, pause puis lecture | Radio arrêtée, Spotify entendu ; journal : `radio arrêtée (Spotify relancé)` | `feature/radios` | OK le 20 déc. 2026  |
| R28 | Après R25 : morceau suivant sur le téléphone (sans pause) | La radio continue, Spotify reste muet (D-28 : un changement de morceau ne compte pas) | `feature/radios` | Conforme le 20 déc. 2026 (sortie de la radio : second appui, R26, ou pause puis lecture, R27) |
| R29 | Radio en cours, `sudo systemctl restart radio` | Radio arrêtée ; Spotify (s'il jouait en silence) de nouveau entendu dans les 10 s ; `amixer -c 1 sget Spotify` : 100 % | `feature/radios` | |
| R30 | Page rechargée (`Ctrl+F5`) avec BP2 et BP3 en `…-midfi.mp3` ; puis taper un lien faux dans BP4 (`http://icecast.radiofrance.fr/fip-midfi2.mp3`), puis le corriger (`…/fip-midfi.mp3`) | Au chargement : « Test du lien par le boîtier… » puis ✓ sous BP2 et BP3 ; BP4 : ✗ moins de 15 s après la frappe, puis ✓ après correction ; aucun bouton à cliquer | `feature/radios` | OK le 20 déc. 2026 (propriétaire) |
| R31 | Enregistrer avec le lien faux dans BP4 | Refusé : « BP4 : illisible par le boîtier : … », ✗ sous le lien, rien d'enregistré | `feature/radios` | OK le 20 déc. 2026 (propriétaire) |
| R32 | Spotify à un niveau d'écoute normal ; appui sur BP2 (Spotify muet, radio) ; puis second appui | Pas de saut de niveau marqué au passage à la radio ni au retour ; journal : `volume radio : … %` | `feature/radios` | OK le 20 déc. 2026 |
| R33 | Radio en cours (Spotify muet ou en pause) : bouger le curseur de volume de Spotify sur le téléphone | La radio monte et descend avec le curseur ; journal : `volume radio : … %` à chaque changement | `feature/radios` | OK le 20 déc. 2026, avec le curseur de Spotify |
| R34 | Page de réglage : correction −6 dB, Enregistrer, pendant une radio | Radio environ deux fois moins forte quelques secondes après, sans coupure ; journal : `correction -6 dB` ; régler ensuite la valeur qui égalise radio et Spotify à l'oreille, la noter ici | `feature/radios` | OK le 20 déc. 2026 : niveaux jugés égaux, correction laissée à 0 dB ; à revoir à l'usage |
| R19 | Station dont le flux donne le titre (ICY, par exemple une station de fluxradios.com) | Ligne 2 : titre en cours, qui défile s'il dépasse 16 caractères | — (Radio France ne donne pas de titre) |  |

## U — Page d'accueil (T38, D-29, D-30)

`reglages.py` v1.6, `facade.py` v1.7, `spotify-event.sh` v1.6,
`reglages-web.service` (groupe `audio`), fusionnée dans `main` en 1.19.0. Journaux : `journalctl -u
reglages-web -u facade -b --no-pager -n 30`. Volume général de départ :
−30 dB sauf lecture en cours (D-30).

| Code | Action | Attendu | Bloque la fusion de | OK / KO, date |
|---|---|---|---|---|
| U1 | Sur le PC : `python tools/test_reglages.py . <dossier temporaire>` | `RESULTAT OK` (91 contrôles, dont page d'accueil, `/etat` Spotify, pause, radio, rien, état périmé, pochette piégée retirée ; `/volume` et `/bouton` : en-tête et origine exigés, bornes, faux `amixer` en panne ; volume de départ D-30 : réglé à 97 sans lecture, laissé en lecture, en pause ou radio, échec sans DAC) | `feature/page-accueil` (fusionnée) | OK 20 déc. 2026 (PC) ; contre-épreuve : sans le contrôle de l'en-tête de `/volume` et `/bouton`, 11 contrôles échouent |
| U2 | Sur le PC : `python tools/test_facade.py . <dossier temporaire>` | `RESULTAT OK` (85 contrôles, dont appui de la page traité comme BP2 à BP4, réveil, demande non rejouée, demande de plus de 10 s ou pendant l'attente ignorée, « arret » = second appui) | `feature/page-accueil` (fusionnée) | OK 20 déc. 2026 (PC) |
| U3 | Sur le PC : hook simulé (`05_BUILD_AND_TEST.md`) avec `COVERS` de trois images, puis un événement de volume, puis une adresse piégée | `COVER_URL` = l'image `…b273…` (640 px) ; gardée sur l'événement de volume ; adresse piégée : `COVER_URL` vide ; sortie 0 | `feature/page-accueil` (fusionnée) | OK 20 déc. 2026 (PC) |
| U4 | Après le déploiement : `systemctl status reglages-web facade --no-pager -n 5` ; `id` du processus de la page : `ps -o user,group,supgrp -C python3` | Les deux actifs ; la page a le groupe `audio` | `feature/page-accueil` (fusionnée) | non rapporté à part ; couvert par U5 à U14 OK (page servie, volume réglé par `amixer`) |
| U5 | `http://raspotify.local/` pendant un morceau Spotify, depuis le téléphone puis le PC | Pochette, titre, artiste, album, avance du morceau ; mise à jour en moins de 3 s au changement de morceau et à la pause (« en pause ») | `feature/page-accueil` (fusionnée) | OK 20 déc. 2026 (retour du propriétaire) |
| U6 | Boîtier en veille : appui sur une station de la page | Boîtier en marche, ampli allumé, LED du bouton en surbrillance, radio jouée ; la page affiche la station puis le titre ou « En direct » ; journal de `facade` : `page : 2`, puis `bouton BP2` | `feature/page-accueil` (fusionnée) | OK 20 déc. 2026 (retour du propriétaire) |
| U7 | Radio en cours : « Arrêter la radio » sur la page ; refaire avec Spotify lancé avant la radio | Radio arrêtée, surbrillance effacée ; Spotify de nouveau audible (comme un second appui) ; bouton « Arrêter la radio » caché | `feature/page-accueil` (fusionnée) | OK 20 déc. 2026 (retour du propriétaire) |
| U8 | Curseur « Volume général » bougé pendant Spotify, puis pendant une radio ; `amixer -c 1 sget 'D10s '` | Le son suit, sans coupure ni craquement ; valeur d'`amixer` = celle de la page ; journal de la page : `volume général : …` au relâchement | `feature/page-accueil` (fusionnée) | OK 20 déc. 2026 (retour du propriétaire) |
| U9 | Volume général de départ (D-30) : a) `sudo reboot`, puis `amixer -c 1 sget 'D10s '` ; b) pendant un morceau Spotify, volume réglé à une autre valeur sur la page, puis `sudo systemctl restart reglages-web` | a) `Playback 97 [76%] [-30.00dB]`, journal : `volume général de départ : 97 (-30 dB)` ; b) valeur de la page gardée, son sans saut, journal : `volume général laissé à … : lecture en cours` | `feature/page-accueil` (fusionnée) | OK 20 déc. 2026 (retour du propriétaire) |
| U10 | Deux appareils ouverts sur la page ; bouger le curseur sur l'un | L'autre suit en moins de 3 s | `feature/page-accueil` (fusionnée) | OK 20 déc. 2026 (retour du propriétaire) |
| U11 | `http://raspotify.local/reglages` : enregistrer un réglage (non-régression de W6) | Message vert, retour sur `/reglages` ; lien « Accueil » qui ramène à la page d'accueil | `feature/page-accueil` (fusionnée) | OK 20 déc. 2026 (retour du propriétaire) |
| U12 | Pendant tous ces essais | Musique jamais coupée par la page ou le hook (P2) ; écran LCD inchangé (morceau, radio) | `feature/page-accueil` (fusionnée) | OK 20 déc. 2026 (retour du propriétaire) |
| U13 | Page d'accueil ouverte, au repos : `ps -o pid,%cpu,rss,etime,args -C python3` (G6) | `reglages-web` : quelques % d'un cœur au plus, quelques Mo ; chiffres notés au checkpoint | `feature/page-accueil` (fusionnée) | OK 20 déc. 2026 (retour du propriétaire) |
| U14 | Depuis le PC : `curl -s -o NUL -w "%{http_code}" http://raspotify.local/etat` puis `curl -s -X POST -d n=2 http://raspotify.local/bouton -w "%{http_code}"` | `403` les deux fois, rien ne se passe sur le boîtier (en-tête de la page absent, R10) | `feature/page-accueil` (fusionnée) | OK 20 déc. 2026 (retour du propriétaire) |

## Q — Qualité audio Spotify (D-22)

Configuration modifiée à la main sur le Pi (hors déploiement). Contrôles en
lecture seule : `05_BUILD_AND_TEST.md`, « Contrôle de la configuration de
Raspotify ».

| Code | Action | Attendu | Bloque la fusion de | OK / KO, date |
|---|---|---|---|---|
| Q1 | `journalctl -u raspotify` depuis le dernier démarrage, puis la copie `/media/root-ro/etc/raspotify/conf` | Paramètres chargés : `BITRATE=320`, `FORMAT=S32`, pas de normalisation, pas de `LIBRESPOT_DEVICE` ; même chose dans la copie de la carte | `docs/audio-spotify` | OK 18 déc. 2026 (autre session) : librespot démarré à 22:49:03, après la modification |
| Q2 | Spotify à 80–100 %, ampli plus bas pour retrouver le niveau habituel ; comparer au CD au même niveau d'écoute | Passages forts sans écrasement ; écart avec le CD jugé acceptable par le propriétaire | `docs/audio-spotify` (D-22 acceptée) | OK 18 déc. 2026 (retour du propriétaire) ; proportion des gains non relevée |
| Q3 | `sudo reboot`, puis refaire Q1 | Mêmes paramètres chargés après le redémarrage | — | |

## H — Heure juste et chien de garde de Raspotify (T33, D-24)

Procédure et commandes : `05_BUILD_AND_TEST.md`, « Attente de l'heure et
chien de garde de Raspotify ».

| Code | Action | Attendu | Bloque la fusion de | OK / KO, date |
|---|---|---|---|---|
| H1 | Sur le PC : `python tools/test_facade.py . <dossier vide>` et `bash tools/test_raspotify_garde.sh . <dossier vide>` | `RESULTAT OK` pour les deux | `fix/raspotify-chien-de-garde` (fusionnée) | OK 19 déc. 2026 (PC) |
| H2 | Après le cycle de déploiement : `systemctl cat raspotify` ; `systemctl list-timers raspotify-garde.timer` | Le complément `attente-heure.conf` apparaît après l'unité du paquet ; le timer est programmé (première passe 5 min après le démarrage, puis chaque minute) | `fix/raspotify-chien-de-garde` (fusionnée) | OK 19 déc. 2026 : `bbe85ad` déployé, protection refermée (`overlay`), `attente-heure.conf` présent dans `/media/root-ro`, `ExecStartPre` chargé, timer programmé, `raspotify`, `facade`, `lcd-watcher` actifs |
| H3 | Couper le secteur 10 s, remettre, observer la face avant | Vague jusqu'à l'heure synchronisée (environ 30 s de plus qu'avant), puis fin d'attente et veille ; dans le journal, `Initial clock synchronization` avant le démarrage de librespot | `fix/raspotify-chien-de-garde` (fusionnée) | OK 19 déc. 2026 (retour du propriétaire : « messages clairs ») |
| H4 | Pendant la vague de H3 : chercher `SpotiPi - Salon` dans Spotify, appuyer sur M/A et BP2 | Appareil absent de Spotify ; appuis sans effet (ampli éteint) | — (fusion sans ce test, accord du propriétaire le 19 déc. 2026) | À refaire : Spotify non regardé pendant le démarrage (19 déc. 2026) ; contrôle sans téléphone possible : `pgrep -a librespot` vide pendant `Attente heure` |
| H5 | Après H3 : lancer un morceau, appuyer sur M/A | Comme F6 et F5 : réveil, lecture, puis veille | `fix/raspotify-chien-de-garde` (fusionnée) | OK 19 déc. 2026 (retour du propriétaire : « messages clairs ») |
| H6 | Câble réseau débranché : couper le secteur, remettre, attendre 2 min, rebrancher | Vague tant que le réseau manque, raspotify en `activating` ; au retour du réseau, fin d'attente sans autre action | — (fusion sans ce test, accord du propriétaire le 19 déc. 2026) || OK le 20 déc. 2026 (retour du propriétaire) |
| H7 | Musique en cours, plus de 5 min après le démarrage : `journalctl -u raspotify-garde -b --no-pager` | Aucune relance ; aucune ligne écrite (rien à signaler) | `fix/raspotify-chien-de-garde` (fusionnée) | OK 19 déc. 2026 (retour du propriétaire : « messages clairs ») |
| H8 | Relevé G6 : `systemctl show raspotify-garde -p CPUUsageNSec` après une passe | Quelques dizaines de ms par passe ; `get_throttled` à `0x0` | `fix/raspotify-chien-de-garde` (fusionnée) | OK 19 déc. 2026 (retour du propriétaire : « messages clairs ») |
| H10 | Sur le PC : `python tools/test_lcd_demarrage.py . <dossier vide>` | `RESULTAT OK` (textes, phases, « Pret » puis veille) | `fix/raspotify-chien-de-garde` (fusionnée) | OK 19 déc. 2026 (PC) |
| H11 | Couper le secteur 10 s, remettre, regarder l'écran | `Demarrage` / `Systeme...`, puis `Demarrage  m:ss` avec `Attente reseau` (bref), `Attente heure`, `Lance Spotify...`, puis `Pret, en veille` 2 s et écran noir ; lisible, sans clignotement | `fix/raspotify-chien-de-garde` (fusionnée) | OK 19 déc. 2026 (retour du propriétaire : « messages clairs ») |
| H12 | Pi prêt, en marche : `sudo systemctl restart facade` | Pas d'écran de démarrage : veille directe (D-12) | `fix/raspotify-chien-de-garde` (fusionnée) | OK 19 déc. 2026 (retour du propriétaire : « messages clairs ») |
| H9 | À la prochaine panne : `journalctl -u raspotify-garde -b --no-pager` | `liaison Spotify perdue … : relance de raspotify`, puis l'appareil revient dans Spotify sans intervention | — | KO 19 déc. 2026 avec v1.0 : panne muette à 17:24 (`Spirc shut down unexpectedly`, un seul échec websocket), aucune relance ; corrigé par T36 (H13 à H15) |
| H13 | Sur le PC : `bash tools/test_raspotify_garde.sh . <dossier vide>` | `RESULTAT OK` (21 cas, dont 9 du signe B : délai de grâce, PID précédent, limite par heure) | `fix/raspotify-garde-spirc` (fusionnée) | OK 19 déc. 2026 (PC) |
| H14 | Après le cycle de déploiement : `head -n 6 /usr/local/bin/raspotify-garde.sh` ; musique en cours, plus de 5 min après le démarrage : `journalctl -u raspotify-garde -b --no-pager` | Version v1.1 ; aucune relance | `fix/raspotify-garde-spirc` (fusionnée) | OK 19 déc. 2026 (retour du propriétaire : déploiement fait, v1.1 installée) |
| H15 | À la prochaine panne (`Spirc shut down unexpectedly` dans `journalctl -u raspotify -b`) | Dans les 2 min : `liaison Spotify perdue (Spirc arrêté il y a … s …) : relance de raspotify` dans `journalctl -u raspotify-garde`, l'appareil revient dans Spotify | — | |

## N — Animation « attente de l'heure » du Nano (T34, D-24)

Nano v1.12 téléversé depuis `feature/nano-attente-heure` (contient la v1.11
de `feature/ir-filaire`) ; `facade.py` v1.4 ou plus sur le Pi. Port série lu
sans redémarrer le Nano (`DtrEnable` à faux, `05_BUILD_AND_TEST.md`).

| Code | Action | Attendu | Bloque la fusion de | OK / KO, date |
|---|---|---|---|---|
| N0 | Sur le PC : compilation pour l'ATmega168 ; boucle de la porteuse au désassemblage | Sans erreur ni avertissement (`--warnings all`) ; 8 546 octets, 377 de mémoire vive ; boucle de `salveIr` identique à v1.11 | `feature/nano-attente-heure` | OK 20 déc. 2026 (PC) |
| N1 | Téléversement (le Pi redémarre), port série écouté 150 s | `ETAT attente du Pi`, puis à la première `TRAME 4 1` `ETAT attente de l'heure` ; à la première `TRAME 1 0`, `ETAT fin de l'attente` puis `ETAT veille` ; aucun code `IR` | `feature/nano-attente-heure` | OK 20 déc. 2026 (port série depuis le PC) : `TRAME 4 1` à 19,5 s, `TRAME 1 0` à 51,2 s, veille à 52,8 s, aucun code envoyé ; refait sur le 328 le même jour : `TRAME 4 1` à 17,9 s, fin de l'attente à 50,6 s, veille à 52,1 s |
| N2 | Câble USB débranché : couper le secteur 10 s, remettre, regarder la face avant | Chenillard, vague sur BP1 à BP5 avec M/A qui respire, puis passage en douceur (environ 1 s, sans saut ni clignotement) à la respiration des six LED ensemble ; à la fin, fin d'attente habituelle puis veille (M/A respire) | `feature/nano-attente-heure` || OK 20 déc. 2026 (retour du propriétaire, Nano 328 : démarrage à froid, vague puis respiration commune, lecture) |
| N3 | Avec H6 (câble réseau débranché au démarrage) : pendant la respiration commune, `sudo systemctl stop facade`, attendre 10 s, `sudo systemctl start facade`, puis rebrancher le réseau | Respiration commune tant que le réseau manque ; facade arrêté : retour à la vague après 7 s environ ; facade relancé : de nouveau la respiration commune ; réseau rebranché : fin d'attente puis veille, sans autre action | `feature/nano-attente-heure` || OK le 20 déc. 2026 (retour du propriétaire) |

## Résultats

| Date | Version / branche | Partie | Résultat | Suite |
|---|---|---|---|---|
| 17 déc. 2026 | état trouvé | E1 | OK | E2 dans quelques jours (T08) |
| 17 déc. 2026 | `fix/lcd-remise-en-service` (installé à la main) | A1, A2, A3 | OK (retour du propriétaire) | A4 à A10 |
| 17 déc. 2026 | `fix/lcd-remise-en-service` `dd1905a` | A10 ; conformité Pi/dépôt (P1) : `sha256sum` des 7 fichiers installés identique à `rootfs/` ; `systemd-analyze verify lcd-watcher.service` sans erreur | OK | A4 à A9 |
| 17 déc. 2026 | `feature/encodeur` `6c4fce6` | C1 | OK : A/B = GPIO23/24, bouton = GPIO25 | C2, puis T06 |
| 17 déc. 2026 | `fix/lcd-remise-en-service` `872bb6a` | A4, A5, A6, A7 | OK (retour du propriétaire) | A8, A9 |
| 17 déc. 2026 | `fix/lcd-remise-en-service` `2ec812d` | A8, A9 | partiel (retour du propriétaire) : splash `v1.4` 2025 (T04) ; décompte jusqu'à `-0:00` pendant le redémarrage de Raspotify (T12) | compléter A8 et A9 |
| 17 déc. 2026 | `fix/lcd-remise-en-service` `b170745` | A8, A9 | OK (retour du propriétaire) | fusion dans `main`, avec accord |
| 17 déc. 2026 | `fix/lcd-ecran-repos` `c0aa513` (installé à la main) | A16, A15, A12 | OK (retour du propriétaire) | A13, A14, A11 |
| 17 déc. 2026 | `fix/lcd-ecran-repos` `8fe4c63` (installé à la main) | A13, A14, A11 | OK (retour du propriétaire) ; conformité Pi/dépôt (`sha256sum`) non encore rapportée | fusion dans `main`, avec accord |
| 17 déc. 2026 | `main` `79a5557` (1.6.0) | conformité Pi/dépôt (P1) : `sha256sum` du hook v1.5 et du watcher v1.4 installés identique à `rootfs/` | OK | — |
| 17 déc. 2026 | `chore/outils` `2f99349` | D1, D2, D3, D4 | OK (retour du propriétaire) : premier déploiement par `deploy.ps1`, Pi conforme au dépôt | D5, D6 |
| 17 déc. 2026 | `chore/outils` `7ca8c80` | D5, D6 | OK (retour du propriétaire) : splash `v1.6.0 2f99349`, sauvegarde de l'ancien splash | fusion dans `main`, avec accord |
| 17 déc. 2026 | `chore/tmp-ram` `cbb8414` (installé à la main) | S1, S2 ; S4 partiel ; E (démarrage de 20 h 15) | S1, S2 OK : `/tmp` en tmpfs de 454 Mo, `tmp.mount` identique au dépôt et à l'original ; S4 : 7,4 Mo occupés dans le tmpfs, contenu du `/tmp` privé non listé (motif développé sans root) ; E : sous-tension 20:15:34 → 20:15:38, `0x50000` | S3, S4 (commande corrigée), S5 |
| 17 déc. 2026 | `chore/tmp-ram` `ddfdffd` | E3, S4 | OK : après le réglage du bloc à 5,18 V, `0x0` et aucune sous-tension au démarrage ; `/tmp` privé de Raspotify dans le tmpfs, vide au listage (fichiers temporaires probablement déjà effacés et gardés ouverts), 7,1 Mo occupés | S3, S5 |
| 17 déc. 2026 | `chore/tmp-ram` `eeb2dd0` | S5 | OK : 6,8 Mo dans `/tmp` après plusieurs morceaux, pas d'accumulation ; contrôle des fichiers ouverts par librespot raté (commande cassée par PowerShell, voir `09_PIEGES.md`) | S3 |
| 17 déc. 2026 | `chore/tmp-ram` `37b99dd` | S3 | OK (retour du propriétaire) : splash, écran de repos, lecture normale après le redémarrage ; S1 à S5 tous OK | fusion dans `main`, avec accord |
| 17 déc. 2026 | `feature/sd-lecture-seule` `7feedc9` | S6 | OK : activation à 21:15 (échange supprimé, minuteries désactivées, `overlayroot` installé avec `cryptsetup`), puis `/` en overlay, protections système et démarrage actives, aucun échange ; 761 Mi disponibles | S7, S8, S9 (interrompu par Ctrl+C), S10, S11 |
| 17 déc. 2026 | `feature/sd-lecture-seule` `fab1452` | S7 | OK : 0 Ko et 0 écriture sur la carte en 15 min de lecture ; `/var/lib/systemd/timesync/clock` modifié dans la surcouche en RAM (outil passé en v1.2 pour le dire) | S8, S9, S10, S11 |
| 17 déc. 2026 | `feature/sd-lecture-seule` `e600bab` | S8, S9 | OK : écran et musique normaux avec la protection (retour du propriétaire) ; `deploy.ps1` refusé (`INSTALLATION REFUSÉE`, code 3), rien d'installé | S10, S11 |
| 17 déc. 2026 | `feature/sd-lecture-seule` `e3aeb7d` | S10, S11 | OK (retour du propriétaire) : redémarrage normal après coupure par le Nano en pleine lecture ; cycle ouvrir l'écriture, déployer, refermer réussi ; S6 à S11 tous OK | fusion dans `main`, avec accord |
| 17 déc. 2026 | `main` `8c45f9f` (1.9.0) | S11 | KO, corrige le OK précédent : splash `v1.7.0 63939da` (retour du propriétaire), version déployée inchangée ; la fusion a eu lieu sur un S11 non validé | diagnostic sur le Pi, puis S11 à refaire |
| 17 déc. 2026 | `docs/correction-s11` `3e6bfdb` | relevé après S11 | `/etc/cnuma-release` : `v1.7.0`, `63939da`, `BUILD_DATE` 20:04:06 (déploiement de T04, aucun depuis) ; `/` en `overlay`, protections système et démarrage actives (comme S6) | S11 à refaire depuis `main` |
| 17 déc. 2026 | `main` `070f886` (1.9.0) | S11, 2ᵉ essai | OK : ouverture (`disable_overlayfs` passé, `disable_bootro` refusé : « Overlay in use; cannot update fstab »), redémarrage, `ext4`, déploiement, fermeture, redémarrage ; `/` en `overlay`, protections actives, `/etc/cnuma-release` en `v1.9.0 070f886` (22:00:45) ; splash non rapporté | procédure d'ouverture corrigée dans `05_BUILD_AND_TEST.md` |
| 18 déc. 2026 | `feature/nano-veille` `db09302` | F7 à F12 ; protection lecture seule | F7 à F12 OK (retour du propriétaire) ; `/` en `overlay` après le déploiement ; `deploy.ps1 -Verifier` en erreur (sortie non rapportée), SHA déployé non relu | erreur de `-Verifier` à diagnostiquer, F3 câble USB débranché, charge de `facade.py` (F12) |
| 18 déc. 2026 | `feature/nano-veille` `f38c20a` | conformité Pi/dépôt (P1) : `deploy.ps1 -Verifier` | OK : sha256 des 7 fichiers déployés identique à `rootfs/` ; `/etc/cnuma-release` en `v1.9.0 0f66210` (11:21:55), fichiers inchangés depuis ; `/` en `overlay` ; l'erreur précédente n'a pas été reproduite | F12 (identifier les processus), F3 câble USB débranché |
| 18 déc. 2026 | `feature/nano-veille` `53b45ae` (Pi en `0f66210`) | F12 (3 relevés `top`) ; lecture | F12 : toujours un seul `python3` (PID 501, 0 à 18 %), aucun `librespot` listé ; **KO lecture (retour du propriétaire, nouveau) : un changement de morceau coupe le son, il faut ramener la lecture sur le téléphone puis la renvoyer au boîtier** (invariant P2) | diagnostic sur le Pi ; fusion suspendue |
| 18 déc. 2026 | `feature/nano-veille` `b75f259` (Pi en `0f66210`) | diagnostic de la coupure ; F12 | Coupure : `librespot` vivant (PID 548, `NRestarts=0`, 26 Mo), aucune trace de manque de mémoire ni de déconnexion USB dans le noyau, `get_throttled` `0x0`, 747 Mi disponibles, `/` à 616 Ko et `/tmp` vide ; à 12:27:39, `librespot_connect::spirc` : `Invalid state { the provided context has no tracks }` sur la playlist DJ de Spotify (`automix.mode: radio`), puis `failed filling up next_track` : le contexte DJ n'est pas chargé par librespot 0.8.0 (hypothèse, à confirmer avec un album ou une playlist ordinaire). F12 : `facade.py` (PID 501) 6,7 % d'un cœur en moyenne sur 13 min, 8 Mo ; l'attente active de chaque trame (environ 160 ms toutes les 2 s) l'explique ; `librespot` 0,8 % ; `lcd-watcher` (PID 502, Python de `/opt/lcd-venv`) non listé par `ps -C python3` | changement de morceau sur un album ordinaire ; F3 câble USB débranché |
| 18 déc. 2026 | `feature/nano-veille` `59feecc` (Nano v1.6) | séquence de fin de l'attente | à modifier (retour du propriétaire) : après les LED à 100 %, l'extinction doit partir vers la gauche (BP5 vers M/A) | Nano v1.7, puis F13, F14 |
| 18 déc. 2026 | `feature/nano-veille` `664f3eb` (Nano v1.7) | séquence de démarrage | fin vers la gauche OK (« nickel », retour du propriétaire) ; à modifier : pendant l'attente, M/A doit respirer, hors du chenillard | Nano v1.8, puis F13, F14 |
| 18 déc. 2026 | `feature/nano-veille` `0cf88da` (Nano v1.8) | attente du Pi | KO (retour du propriétaire) : respiration de M/A à gros à-coups pendant la montée et la descente (M/A écrite à 0 puis à son niveau à chaque tour) ; vague douce retenue à la place du chenillard | Nano v1.9, puis F13, F14 |
| 18 déc. 2026 | `feature/nano-veille` `a493911` (Nano v1.9) | F13, F14 | OK (retour du propriétaire) : vague douce et respiration de M/A sans à-coups (« nickel ») ; F1 à F14 tous OK | fusion dans `main` en 1.10.0, avec accord ; redéploiement depuis `main` |
| 18 déc. 2026 | `feature/ir-ampli` `0325d49` (Nano v1.10) | téléversement sur COM9 ; journal du port série (lu sans redémarrer le Nano) | Téléversement OK (7 694 octets) ; Nano en v1.10 (`h` : « ampli éteint »), Pi revenu en veille sans aucun code envoyé ; passage en marche : `AMPLI allumage`, `IR C03F`, puis `IR CE31` deux fois ; retour en veille : `AMPLI extinction`, `IR C03F`, `IR 9F60`. Réaction de l'ampli non observée (carte infrarouge pas encore essayée) | mesures de la carte, essai sous tension, puis I2 à I9 |
| 18 déc. 2026 | `feature/ir-ampli` `d2e1517` (Nano v1.10) | émission continue de 45 s (`i0000`, 180 émissions) ; I2, I4 | 180 émissions sur 180 confirmées par le Nano ; I4 OK (retour du propriétaire) : l'ampli s'allume et passe sur VID3, donc carte, constructeur `80 70` et ordre des bits (poids faible d'abord) bons ; I2 OK par I4 | I6, I3, I5, I7 à I9 |
| 18 déc. 2026 | `feature/ir-ampli` `ac76506` (Nano v1.10) | I5 à I9 | OK (retour du propriétaire) : `C03F` est bien une mise en marche (ampli déjà allumé : il reste allumé) ; I3 non rapporté | I3, puis fusion dans `main`, avec accord |
| 18 déc. 2026 | `feature/veille-auto` `7d22854` (déployé à 15:37) | V2 | non concluant : le délai de 60 s et son retrait collés ensemble (bloc de SPS-R018), délai revenu à 15 min une seconde après (15:41:50 / 15:41:51) ; déploiement conforme (`v1.10.0 7d22854`, `facade.py` v1.1), pause vue (`STATE=paused`) ; protection lecture seule encore ouverte (`ext4`) | V4 (pause depuis 15:43, veille attendue vers 15:58), V2 en deux blocs, refermer la protection |
| 18 déc. 2026 | `feature/veille-auto` `76b18b0` (Pi en `7d22854`) | V4 | OK (retour du propriétaire) : pause depuis 15:43, veille vers 15:58, ampli éteint et écran noir | V5, V3, V6, V2 (facultatif), refermer la protection |
| 18 déc. 2026 | `feature/veille-auto` `27b4837` (Pi en `7d22854`) | conformité Pi/dépôt (P1) après fermeture de la protection et redémarrage | OK : `/` en `overlay` ; `/etc/cnuma-release` `v1.10.0 7d22854` ; `facade.py` v1.1 ; `facade`, `lcd-watcher`, `raspotify` actifs ; `deploy.ps1 -Verifier` : sha256 des 7 fichiers identiques à `rootfs/`, résultat OK. La configuration déployée est bien sur la carte SD | I3, V5, V3, V6 |
| 18 déc. 2026 | `feature/ir-ampli` `d4d8bf3` (Nano v1.10) | I3 | OK (retour du propriétaire) : lecture lancée boîtier en veille, ampli éteint, l'ampli s'allume sur VID3 ; délai non relevé ; I1 à I9 tous OK | fusion dans `main` en 1.11.0, avec accord |
| 18 déc. 2026 | `feature/veille-auto` `c40bc34` (Pi en `7d22854`) | état avant V3, V5 ; V1 relancé ; V6 | état conforme : `v1.10.0 7d22854`, `/` en `overlay`, `facade` actif, `NRestarts=0`, aucun délai de test ; `raspotify.local` répond depuis le PC ; V1 `RESULTAT OK` ; V6 accepté sur la simulation (propriétaire), V2 rendu facultatif | V3, V5 sur le Pi à la prochaine écoute (avec `ps` de `facade` et `librespot`, `get_throttled`, `journalctl -u facade`), puis fusion dans `main` en 1.12.0 |
| 18 déc. 2026 | `feature/veille-auto` `61d21e8` (Pi en `7d22854`) | réveil par une lecture ; G6 ; début de V3 | réveil OK (retour du propriétaire) : lecture lancée à 16:39:57 depuis la veille du démarrage (15:53, pas une veille automatique), ampli allumé sur VID3 avec la musique ; G6 : `facade.py` v1.1 (PID 513) 6,6 % d'un cœur en moyenne sur 47 min, 8,5 Mo (v1.0 : 6,7 %, 8 Mo), `librespot` 0,1 %, 31 Mo ; `get_throttled` `0x0` | V3 (aucune `veille` dans `journalctl -u facade` après 16:55, musique jamais coupée), V5 strict (relance après une veille automatique), puis fusion dans `main` en 1.12.0 |
| 18 déc. 2026 | `feature/veille-auto` `4b5e2e8` (Pi en `7d22854`) | V3 | OK (retour du propriétaire) : aucune veille, musique jamais coupée | V5 strict (relance après une veille automatique), puis fusion dans `main` en 1.12.0 |
| 18 déc. 2026 | `feature/veille-auto` `3f3e378` (Pi en `7d22854`) | V5 | OK (retour du propriétaire) : ampli rallumé sur VID3 après une veille automatique ; V1, V3 à V6 OK (V6 sur PC), V2 facultatif | fusion dans `main` en 1.12.0 ; redéploiement (`/etc/cnuma-release`) groupé avec le prochain déploiement de code |
| 18 déc. 2026 | `main` `92b9a6e` (Pi en `7d22854`) | lecture de BP2 à BP4 par le Pi (avant T17) | OK : SPI désactivé ; GPIO9, 10, 22 à `lo` au repos ; BP2 → GPIO9, BP3 → GPIO10, BP4 → GPIO22, chacun seul (`00_CONTEXT.md` § 2) | T17 sur `feature/boutons` |
| 18 déc. 2026 | `feature/boutons` `e25b832` | déploiement de `facade.py` v1.2 ; conformité (P1) | OK : protection ouverte, seul `facade.py` installé (sauvegarde `/var/backups/spotysalon/20261218-171114`), `facade` redémarré, `/etc/cnuma-release` `v1.12.0 e25b832` ; après fermeture : `/` en `overlay`, `deploy.ps1 -Verifier` : 7 fichiers conformes | journal de `facade` après redémarrage, `findmnt /media/root-ro` (T18), B2 à B7, B9 |
| 18 déc. 2026 | `feature/boutons` `55c3f1d` (Pi en `e25b832`) | B2 à B7, B9 | B2 à B7 OK (retour du propriétaire) ; B9 : `facade.py` v1.2 (PID 507) 7,9 %, 8,5 Mo sur 4 min 33 | journal de `facade` au démarrage et `findmnt /media/root-ro` non rapportés (le second pour T18) ; fusion dans `main` en 1.13.0, avec accord |
| 18 déc. 2026 | `feature/boutons` `a1f2129` | fusion | T17 validée par le propriétaire : B1 à B7 et B9 OK, B8 à l'usage (logique vérifiée par B1) | fusion dans `main` en 1.13.0 |
| 18 déc. 2026 | `main` 1.12.0 (Pi en `7d22854`, `facade.py` v1.1) | V6 sur le boîtier | OK (retour du propriétaire) : appui sur M/A sans lecture, veille au bout de 15 min, ampli éteint ; complète la validation sur PC | — |
| 18 déc. 2026 | `feature/page-web` `31573dd` (Pi en `e25b832`) | essai de D-16 : écriture dans `/media/root-ro` | création d'un fichier puis `remount,ro` : OK, visible aussitôt par `/`, présent après redémarrage (`overlay`) ; ménage (suppression) puis `remount,ro` : **KO**, « mount point is busy », couche restée en `rw,relatime` (`09_PIEGES.md`) | refermer la couche (vider le cache, sinon redémarrer) ; méthode d'écriture de D-16 à revoir |
| 18 déc. 2026 | `feature/page-web` `855a77a` (Pi en `f129605`) | déploiement ; W4, W5 (PC), W6 | déploiement `v1.13.0 f129605`, protection refermée (`overlay`) ; stations BP2 et BP3 enregistrées protection ouverte avant le redémarrage de 18:12, conservées ; W4 OK ; W5 : page ouverte depuis le PC (téléphone non rapporté) ; W6 OK (chemin D-16 complet) ; question du propriétaire : radio non lancée par BP2 (normal, T20) ; ampli non allumé lors d'un réveil, peut-être infrarouge masqué | W5 téléphone, ampli par BP2 hors du trajet infrarouge, W7 à W12, `deploy.ps1 -Verifier` |
| 18 déc. 2026 | `feature/page-web` `cd337a0` (Pi en `f129605`) | W7 | OK (retour du propriétaire) : réglages écrits protection active conservés après redémarrage | W5 téléphone, ampli par BP2, W8 à W12, `deploy.ps1 -Verifier` |
| 18 déc. 2026 | `feature/page-web` `0718fd8` (Pi en `f129605`) | W8 | OK (retour du propriétaire) : valeur invalide refusée par message, réglages inchangés | W5 téléphone, ampli par BP2, W9 à W12, `deploy.ps1 -Verifier` |
| 18 déc. 2026 | `feature/page-web` `f84957d` (Pi en `f129605`) | W5, W9 à W12 | OK (retour du propriétaire) ; W12 : chiffres de `ps` non rapportés | ampli par BP2 hors du trajet infrarouge, `deploy.ps1 -Verifier`, puis fusion dans `main` en 1.14.0 |
| 18 déc. 2026 | `feature/page-web` `6d6c7ed` (Pi en `f129605`) | conformité (P1) ; ampli par BP2 | `deploy.ps1 -Verifier` : 11 fichiers conformes, protection active ; ampli allumé par un réveil sur BP2 (retour du propriétaire) : l'échec précédent venait sans doute de l'infrarouge masqué ; W1 à W12 OK | fusion dans `main` en 1.14.0 ; chiffres G6 de `reglages-web` à relever |
| 18 déc. 2026 | `docs/audio-spotify` `dc23b2f` (config modifiée à la main sur le Pi) | Q1, Q2 | Q1 OK (autre session) ; Q2 OK (retour du propriétaire) : D-22 acceptée | Q3 (après redémarrage) ; relevé de la config pour confirmer le dépôt |
| 20 déc. 2026 | `feature/nano-attente-heure` `0e13b3c` (Nano v1.12, 168), puis v1.10 (328) | démarrage à froid (F2, H3) | KO (retour du propriétaire) : Nano figé à la mise sous tension avec v1.12 sur le 168 puis v1.10 sur un 328, reset nécessaire ; cause : câblage de la carte d'interface après les soudures de D7 et D4 (`09_PIEGES.md`) ; OK après reprise du câblage, v1.10 sur le 328 ; v1.12 remise sur le 328, démarrage confirmé par le propriétaire | N2, N3, L1 à L5 |
| 20 déc. 2026 | `feature/nano-attente-heure` `aa88a9a` (Nano v1.12, 328, f1) | L2, entrée de l'ampli | KO (retour du propriétaire) : ampli sans réaction en f1, ni avec la sortie IR OUT du DVD branchée directement ; entrée « Remote IR Input » hors service ; seconde LED sur la façade (T30) posée, l'ampli obéit bien | T31 abandonnée (D-27) ; I10, I11 sur `docs/ir-deux-diodes` |
| 20 déc. 2026 | `feature/nano-attente-heure` `a862a8a` (Nano v1.12, 328) | N3, H6 | OK (retour du propriétaire) | fusion de la branche dans `main` |
| 20 déc. 2026 | `feature/page-accueil` `57e51e5` (déployée, protection ouverte puis refermée) | U5 à U14 (dont U9 : −30 dB au démarrage, volume laissé pendant une lecture) | OK (retour du propriétaire) | fusion dans `main` en 1.19.0 |
