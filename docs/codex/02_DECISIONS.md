# 02 — Décisions

Format : contexte, décision, options étudiées, justification, conséquences,
date, statut (proposé, accepté, remplacé, abandonné). Une décision acceptée
ne se modifie pas en silence : elle est remplacée par une nouvelle décision
qui cite la précédente. Prochain numéro : D-28 (D-20 et D-21 sont pris sur `feature/radios`, D-23 sur
`feature/ir-filaire`).

## D-01 — Raspotify comme seul lecteur

- Date : 17 décembre 2026 — Statut : accepté (constat)
- Décision : Raspotify (librespot) est le seul récepteur audio ; Volumio et les
  essais précédents ne sont plus installés.
- Justification : inventaire du 17 décembre 2026 : seul `raspotify.service`
  tourne, aucun autre lecteur installé.

## D-02 — Chaîne d'affichage par le hook librespot

- Date : 17 décembre 2026 — Statut : accepté
- Décision : l'écran est alimenté par le hook `LIBRESPOT_ONEVENT`
  (`spotify-event.sh`) qui écrit l'état en RAM (`/run/librespot`), lu par
  `lcd-watcher.py`. On reprend la génération v1.3 (septembre 2025) plutôt que
  de la réécrire.
- Options étudiées : réécrire un service unique ; réparer l'ancien
  `lcd_daemon.py`.
- Justification : la v1.3 affiche déjà tout ce qui est demandé (titre,
  artiste, volume, temps restant) ; il ne manquait que le branchement.
- Conséquences : `lcd_daemon.py` et `lcd-daemon.service` sont abandonnés
  (D-03).

## D-03 — Abandon de `lcd-daemon`

- Date : 17 décembre 2026 — Statut : accepté
- Décision : `lcd-daemon.service` est désactivé ; ses fichiers restent sur le
  Pi jusqu'au ménage (T09).
- Justification : il lit `/run/nowplaying.json`, que plus rien n'écrit, et
  entre en conflit avec le watcher pour l'écran.

## D-04 — Dépôt public et socle de méthode HATic

- Date : 17 décembre 2026 — Statut : accepté
- Décision : dépôt public `cnuma/SpotySalon`, règles de méthode reprises de
  HATic (`SOCLE_MANIFEST.md`).
- Options étudiées : dépôt privé ; reprendre `cnuma/volumioCase` (nom
  inadapté, code obsolète) ; Git local seulement.
- Conséquences : aucun secret ni adresse dans le dépôt (G9) ; `volumioCase`
  reste intact et est cité comme origine.

## D-05 — Fichiers du Pi sous `rootfs/`, commandes par le propriétaire

- Date : 17 décembre 2026 — Statut : accepté
- Décision : les fichiers installés sur le Pi sont versionnés sous `rootfs/`
  à leur chemin réel. Les commandes sur le Pi (récupération, déploiement,
  tests) sont lancées par le propriétaire, par copier-coller.
- Options étudiées : accès SSH direct de l'agent par clé.
- Justification : pas de nouvel accès au Pi à créer ni à protéger.

## D-06 — Encodeur rotatif non activé

- Date : 17 décembre 2026 — Statut : accepté
- Contexte : librespot n'a pas de commande locale (pas de MPRIS) ; piloter
  volume et pause depuis l'encodeur demandait l'API Web de Spotify (jeton
  sur le Pi) ou un volume local indépendant du téléphone.
- Décision : l'encodeur n'est pas activé. Le volume et la pause se règlent au
  téléphone (99 % de l'usage, selon le propriétaire). Le bouton reste en place
  pour l'esthétique, ou sera retiré plus tard.
- Options étudiées : A API Web de Spotify (recommandée si besoin un jour) ;
  B mixeur matériel du DAC, sans pause ; C changer de récepteur (spotifyd).
- Conséquences : T06 et T07 abandonnés ; le brochage relevé (GPIO23/24/25,
  `00_CONTEXT.md` § 2) et `tools/pi/find-encoder-pins.sh` sont conservés pour
  une reprise éventuelle ; tant que le module reste câblé, le contrôle C2
  (pas de 5 V sur les GPIO, P6) reste recommandé.

## D-07 — Écran de repos : message d'attente puis rétroéclairage éteint

- Date : 17 décembre 2026 — Statut : remplacé par D-08 (avant toute mise en œuvre)
- Contexte : quand la lecture passe sur un autre appareil, librespot envoie
  `session_disconnected` puis `stopped` (relevé du 17 déc. 2026). Le hook
  garde le dernier morceau et le watcher n'a pas d'écran « rien en cours » :
  le dernier `Artiste - Titre` défile sans fin, temps figé. Au démarrage,
  l'écran affiche `Vol:000 --:--` (T10).
- Décision : à l'arrêt (`stopped`, `session_disconnected`) et au démarrage,
  l'écran affiche un message d'attente, puis le rétroéclairage s'éteint après
  N minutes ; il se rallume au prochain morceau. La pause garde l'affichage
  du morceau (A5). Texte du message et valeur de N : à confirmer par le
  propriétaire.
- Options étudiées : A message d'attente seul ; C écran éteint tout de suite
  (on ne voit plus que le boîtier est en marche).
- Conséquences : hook et watcher modifiés sur une branche dédiée (T12) ;
  rétroéclairage pilotable par le PCF8574 à vérifier sur le Pi.

## D-08 — Écran de repos : nom de l'appareil seul, toujours allumé

- Date : 17 décembre 2026 — Statut : accepté
- Contexte : celui de D-07, qu'elle remplace.
- Décision : à l'arrêt (`stopped`, `session_disconnected`) et au démarrage,
  l'écran affiche seulement `SpotiPi - Salon` (ni volume, ni temps, ni
  défilement) ; le rétroéclairage reste toujours allumé. Le morceau
  réapparaît au prochain `playing` / `track_changed`. La pause garde
  l'affichage du morceau (A5).
- Options étudiées : D-07 (message, puis rétroéclairage éteint après N
  minutes) ; message `En attente` en plus du nom.
- Justification (propriétaire) : on voit bien qu'il est en attente puisque
  rien ne bouge ; écran toujours allumé.
- Conséquences : hook et watcher modifiés sur `fix/lcd-ecran-repos` (T12),
  après la fusion de `fix/lcd-remise-en-service` ; pas de gestion du
  rétroéclairage.
- Mise en œuvre (T12, 17 déc. 2026) : l'écran de repos se déclenche sur
  `stopped` seul ; `session_disconnected`, toujours suivi de `stopped` dans
  le relevé, n'est pas utilisé, pour ne pas masquer une lecture qui
  continuerait. Raspotify arrêté sans événement : détecté par le numéro du
  processus librespot (`LIBRESPOT_PID`).

## D-09 — Carte SD écrite seulement lors des mises à jour

- Date : 17 décembre 2026 — Statut : accepté ; méthode A choisie le 17 déc. 2026
- Contexte : l'Arduino Nano coupe l'alimentation du Pi brutalement, sans
  arrêt du système (R8) ; toute écriture en cours sur la carte SD peut alors
  l'abîmer. T11 a déjà mis `/tmp` en RAM.
- Décision (propriétaire) : en utilisation normale, rien n'écrit sur la
  carte SD ; tout ce qui écrit est en mémoire vive. La carte n'est écrite que
  lors d'une mise à jour du code (déploiement, mise à jour du système).
- Options à étudier (T15) : A système en lecture seule avec surcouche en RAM
  (« Overlay File System » de Raspberry Pi OS), écriture rouverte le temps
  d'une mise à jour ; B déplacer en RAM un par un ce qui écrit (échange,
  journaux, horloge sauvegardée…), sans garantie d'écriture nulle.
- Conséquences : inventaire de ce qui écrit sur la carte avant tout choix ;
  `tools/deploy.ps1` devra tenir compte du mode lecture seule (un fichier
  installé dans la surcouche en RAM serait perdu au redémarrage) ; T14
  (arrêt propre) regroupé dans T15.
- Mesure avant choix (17 déc. 2026, `audit-ecritures-sd.sh`) : environ
  925 Ko/h écrits en lecture, en continu (journal ext4, horloge de
  `timesyncd`) ; écrivains possibles : échange sur la carte, minuteries.
  Déplacer les écrivains un par un (B) ne garantit pas zéro.
- Méthode retenue (propriétaire) : A. Système (`/`) et partition de
  démarrage en lecture seule (`raspi-config` : `enable_overlayfs`,
  `enable_bootro`) ; avant activation, échange désactivé et supprimé
  (`dphys-swapfile`), minuteries `apt-daily`, `apt-daily-upgrade` et
  `man-db` désactivées (elles rempliraient la RAM pour rien). Une mise à
  jour désactive la protection, redémarre, installe, réactive et redémarre
  (deux coupures de la musique) ; `deploy-install.sh` v1.1 refuse
  d'installer quand `/` est en overlay. Les mises à jour du système se
  font à la main, protection désactivée.

## D-10 — Le Pi toujours alimenté, veille tenue par le Pi, signalée au Nano par la ligne d'un bouton

- Date : 18 décembre 2026 — Statut : accepté (principe)
- Contexte : aujourd'hui seul le Nano est alimenté au démarrage et le bouton
  marche/arrêt met le Pi sous tension : il faut attendre le démarrage du Pi
  pour écouter Spotify. L'écran est alimenté et commandé par le Pi ; la LED
  du bouton marche/arrêt, par le Nano. Le Nano et le Pi n'ont aucune liaison
  entre eux, sauf les lignes des boutons qu'ils lisent tous les deux
  (schéma du 21 mars 2022, `00_CONTEXT.md` § 2).
- Décision (propriétaire) : le Nano met le Pi sous tension dès son propre
  démarrage. Le bouton marche/arrêt ne coupe plus le Pi : il fait passer de
  veille (écran noir, LED qui respire) à marche et inversement. Le Pi lit le
  bouton et tient seul l'état (G2) ; il l'envoie au Nano en codes sur la
  ligne d'un autre bouton, à une vitesse qu'un appui humain ne peut pas
  produire.
- Options étudiées : A le Nano et le Pi comptent chacun les appuis (désaccord
  possible, par exemple après un appui pendant le démarrage du Pi) ; B le Pi
  décide et prévient le Nano par une ligne de bouton (retenue) ; C fil
  ajouté entre le Pi et le Nano (soudure). Variante du propriétaire : une
  combinaison de boutons à 0 pour entrer en mode communication ; inutile, le
  repos étant déjà à 0 et le Nano pouvant distinguer les niveaux.
- Justification : aucune modification de la carte, un seul propriétaire de
  l'état. Sur une ligne dont l'entrée du Nano est analogique, trois niveaux
  se distinguent : repos 0 V, Pi environ 3,3 V, appui +5V (si le commun des
  boutons est le +5V). Les entrées A6 et A7 ne savent que lire : JP1-5 ou
  JP1-6 conviennent au sens Pi → Nano ; le bouton de cette ligne reste
  utilisable. Côté Pi, la résistance de 10 k limite le courant à 0,5 mA au
  plus en cas d'appui simultané.
- Conséquences : nouveau programme du Nano (T16), versionné dans le dépôt
  hors de `rootfs/` ; service du Pi qui lit le bouton marche/arrêt, commande
  le rétroéclairage et envoie l'état ; message court avec somme de contrôle,
  répété toutes les quelques secondes (« Pi vivant ») ; tant qu'aucun
  message valable n'est reçu, le Nano montre un état « démarrage ». Un sens
  Nano → Pi éventuel (A0 à A3) n'autorise jamais le Nano à forcer 0 V sur
  une ligne (un appui mettrait le +5V sur sa sortie). R8 change de nature :
  le Pi n'est plus coupé par le bouton.
- Relevé du 18 déc. 2026 (`diag-boutons`) : commun des boutons au +5V ;
  M/A sur JP1-1 (A0, GPIO17), sa LED sur D11 (D10 d'abord, inversion corrigée) ; BP5 (JP1-2) en défaut, à
  écarter de la liaison. Ligne de la liaison proposée : JP1-6 (BP1, A7,
  GPIO11).
- Réponses du propriétaire (18 déc. 2026) : une lecture lancée du téléphone
  en veille fait passer en marche ; aucune coupure du Pi par le bouton (une
  coupure électrique du boîtier suffit en cas de blocage) ; LED : chenillard
  gauche → droite → gauche à la mise sous tension, M/A en double
  clignotement tant que le Pi n'a pas parlé, M/A qui respire en veille,
  toutes les LED à niveau réduit en marche (pièce sombre, 20 à 30 %), et un
  bouton en surbrillance (radio lancée, plus tard) : le niveau de marche et
  la surbrillance sont commandés par le Pi dès la v1.0 du Nano
  (`nano/README.md`).

## D-11 — Écran noir en veille

- Date : 18 décembre 2026 — Statut : accepté
- Contexte : D-10 introduit l'état veille. D-08 affiche `SpotiPi - Salon`,
  rétroéclairage allumé, quand rien ne joue.
- Décision (propriétaire) : en veille, l'écran est noir (rétroéclairage
  éteint, rien d'affiché). D-08 reste valable en marche, quand rien ne joue.
- Conséquences : `lcd-watcher` (seul propriétaire de l'écran, P4) lit l'état
  veille / marche écrit en RAM par le service du Pi qui lit M/A ; une
  lecture lancée du téléphone fait passer en marche (D-10).
## D-12 — Démarrage discret : veille dès la mise sous tension

- Date : 18 décembre 2026 — Statut : accepté
- Contexte : avec D-10, le Pi démarre avec le Nano ; le splash et
  l'écran allumé au démarrage rendaient le boîtier « visible ».
- Décision (propriétaire) : après une mise sous tension, le boîtier est en
  veille : écran noir, pas de splash ; seuls un appui sur M/A ou une lecture
  lancée depuis le téléphone le réveillent. Le splash (version, commit) est
  affiché 3 s au premier réveil après une mise sous tension, puis plus
  jusqu'à la coupure suivante.
- Limite acceptée (propriétaire) : le PCF8574 du LCD démarre sorties à 1,
  rétroéclairage allumé, jusqu'à ce que le Pi l'éteigne : quelques
  secondes après une coupure du secteur.
- Mise en œuvre : `lcd-splash.service` v1.2 lancé tôt (`sysinit.target`,
  sans attendre le réseau) éteint le rétroéclairage ; `facade.py` écrit
  `ETAT=veille` dans `/run/spotysalon/etat` ; `lcd-watcher` v1.5 éteint
  l'écran en veille et affiche le splash au premier réveil (repère
  `/run/spotysalon/splash_vu`, en RAM).

## D-13 — Ampli allumé et éteint par infrarouge, depuis le Nano

- Date : 18 décembre 2026 — Statut : accepté
- Contexte : le boîtier est relié à un ampli Harman Kardon ancien, à
  télécommande infrarouge ; il faut l'allumer et le mettre sur l'entrée du
  DAC quand on lance une lecture. Codes du propriétaire : constructeur
  `8070`, mise en marche `C03F`, entrée VID3 `CE31`, arrêt `C03F` puis
  `9F60`.
- Décision (propriétaire) : une LED infrarouge sur **D4 du Nano**. À chaque
  passage en marche (lecture lancée du téléphone ou M/A), mise en marche
  puis VID3 ; au retour en veille par M/A, arrêt de l'ampli.
- Raisons du Nano plutôt que le Pi : le Nano reçoit déjà l'état veille /
  marche (D-10) ; porteuse à 38 kHz régulière (pas de système
  d'exploitation) ; aucun changement sur le Pi (ni `config.txt`, ni paquet,
  ni protection à ouvrir) ; seul propriétaire de la LED (G2). Sur le Pi, il
  fallait GPIO18, la superposition `pwm-ir-tx`, `ir-ctl` et un fil de plus
  par la nappe.
- Conséquences : le Nano n'envoie un code que si le dernier ordre change
  (rien au démarrage en veille) ; un redémarrage du Pi ou de `facade` en
  marche éteint l'ampli (retour en veille, D-12) ; un ampli éteint à sa
  télécommande n'est pas rallumé par une nouvelle lecture tant que le
  boîtier reste en marche (`nano/README.md`). `C03F` est supposé être une
  mise en marche, pas une bascule (la procédure d'arrêt du propriétaire
  commence par lui) : test I5.

## D-14 — Veille automatique après 15 minutes sans lecture

- Date : 18 décembre 2026 — Statut : accepté
- Contexte : l'ampli chauffe même quand il ne joue pas ; avec D-13, il
  reste allumé tant que le boîtier est en marche, c'est-à-dire jusqu'à un
  appui sur M/A.
- Décision (propriétaire) : en marche, sans lecture pendant 15 minutes, le
  boîtier repasse en veille (écran noir, LED de veille) et le Nano éteint
  l'ampli. « Sans lecture » : en pause, à l'arrêt, ou librespot absent. Un
  nouveau stream réveille tout (D-10, D-13).
- Mise en œuvre : `facade.py` v1.1 (seul propriétaire de l'état, G2) ; le
  délai repart à chaque passage en marche et tant qu'une lecture est en
  cours. Réglable pour les tests par la variable d'environnement
  `FACADE_INACTIVITE_S` (secondes), sans modifier le fichier installé.

## D-15 — Page web de réglage sur le Pi

- Date : 18 décembre 2026 — Statut : accepté
- Contexte : le délai de veille automatique est figé à 15 min (D-14) ;
  les boutons BP1 à BP5 ne servent plus depuis Volumio ; le propriétaire
  veut lancer des radios en direct sans passer par le téléphone (T20).
- Décision (propriétaire) : un service web sur le Pi, joignable depuis le
  réseau de la maison, permet de régler : le délai de retour en veille
  (D-14) ; pour chaque bouton radio, le nom de la station et l'adresse de
  son flux (par exemple les liens de fluxradios.com) ; le volume de la radio
  (D-17). **Sans mot de passe** pour commencer : « on verra à l'usage ».
  Accès par le nom local `raspotify.local` (mDNS, déjà publié par le Pi :
  répond depuis le PC le 18 déc. 2026), jamais depuis l'extérieur de la
  maison.
- Options étudiées : page protégée par un mot de passe ; aucun service web
  (fichier de réglages modifié par SSH) ; adresse DDNS (écartée : il
  faudrait ouvrir un port de la box, la page sans mot de passe et SSH
  seraient exposés à internet ; un accès à distance passerait plutôt par un
  réseau privé, VPN, sujet non ouvert).
- Conséquences : nouvelle surface réseau, inscrite dans
  `08_RISKS_AND_DEBT.md` avant la fusion de T18 ; `facade.py` lit le délai
  dans le fichier de réglages, avec 15 min par défaut si le fichier manque
  ou est illisible. Mise en œuvre envisagée, à confirmer dans T18 : Python
  du système, bibliothèque standard seulement (aucun paquet à installer),
  port à choisir.

## D-16 — Réglages écrits sur la carte SD au moment de l'enregistrement (complète D-09)

- Date : 18 décembre 2026 — Statut : accepté
- Contexte : avec D-09, tout ce qui est écrit en usage normal va dans la
  surcouche en RAM et disparaît au redémarrage ; les réglages de D-15
  seraient perdus.
- Décision (propriétaire, option A) : quand on clique sur « Enregistrer »
  dans la page web, le service rouvre brièvement en écriture la couche
  réelle de la carte (sous la surcouche en RAM), y écrit le fichier de
  réglages, force l'écriture, puis la referme en lecture seule ; il met à
  jour la même copie dans la surcouche. C'est le seul écart admis à D-09 :
  des écritures rares, de quelques Ko, déclenchées par le propriétaire.
- Options étudiées : B partition dédiée aux réglages, hors protection
  (propre, mais repartitionnement de la carte, lourd et risqué) ; C
  réglages gardés en RAM seulement (perdus à chaque coupure).
- Conséquences : à vérifier sur le Pi avant tout code : point de montage de
  la couche réelle avec `overlayroot` (`/media/root-ro` attendu) et droits
  nécessaires pour la remonter (root : le service, ou un petit programme
  d'aide, en a besoin). Écriture atomique (fichier temporaire, `fsync`,
  renommage) pour qu'une coupure pendant l'écriture (R8) laisse l'ancien
  fichier intact. Le déploiement (`deploy.ps1`) ne doit jamais écraser ce
  fichier. Ligne au registre des risques avant la fusion de T18.

## D-17 — Radios en direct : trois boutons, Spotify prioritaire, volume par la page web

- Date : 18 décembre 2026 — Statut : accepté
- Contexte : T17 (lecture des boutons par le Pi) et T20 (radios en direct).
  Le Pi ne peut pas lire BP1 : sa ligne (GPIO11) porte la liaison Pi → Nano
  (D-10) ; BP5 est en défaut (T21). Librespot n'a aucune commande locale :
  le Pi ne sait pas mettre Spotify en pause (D-06).
- Décision (propriétaire) :
  - **trois boutons radio dans un premier temps : BP2 (GPIO9), BP3
    (GPIO10), BP4 (GPIO22)** ; BP5 (GPIO27) s'y ajoutera après sa
    réparation (T21) ; BP1 n'est pas utilisé tant que sa ligne sert à la
    liaison (un retour de BP1 par le Nano est écarté pour l'instant) ;
  - **Spotify prioritaire** : un appui sur un bouton radio pendant une
    lecture Spotify est **refusé** (message à l'écran) ; une lecture
    Spotify lancée du téléphone pendant une radio arrête la radio ;
  - **volume de la radio réglé dans la page web** (D-15) ; par l'encodeur
    rotatif ensuite, une fois la radio validée (décision à venir, qui
    remplacera D-06 en partie).
- Options étudiées : cinq boutons (retour de BP1 par le Nano) ; radio et
  Spotify mélangés ; volume par l'encodeur dès le départ.
- Conséquences, à étudier dans T20 : un second lecteur sur le Pi (`mpv`
  envisagé) ; partage du DAC `hw:1,0` avec librespot sans couper Spotify
  (mélangeur ALSA `dmix` envisagé : il touche la chaîne audio, à tester
  avant tout, P2) ; un appui radio fait passer en marche (écran, ampli
  allumé, D-10, D-13) ; une radio qui joue compte comme une lecture pour la
  veille automatique (D-14) ; la station est affichée par `lcd-watcher`,
  seul propriétaire de l'écran (P4). À préciser au début de T20 : effet
  d'un appui sur le bouton de la station en cours (arrêt ou rien), et
  Spotify en pause (radio autorisée, puis arrêtée si Spotify reprend).

## D-18 — Boutons BP2 à BP4 lus par `facade.py` ; un appui réveille le boîtier

- Date : 18 décembre 2026 — Statut : accepté
- Contexte : T17, socle des radios (D-17). Relevé du 18 déc. 2026 sur le
  Pi : SPI désactivé ; GPIO9, 10, 22 à 0 au repos ; BP2 met GPIO9 à 1, BP3
  GPIO10, BP4 GPIO22, chacun seul (`00_CONTEXT.md` § 2).
- Décision (propriétaire) : les boutons sont lus par `facade.py` (option
  A), déjà seul propriétaire de l'état veille / marche et de la liaison vers
  le Nano. Un appui validé sur BPn : réveille le boîtier s'il est en veille
  (écran, et ampli par le Nano, D-13) ; met la LED de BPn en surbrillance ;
  relance le délai de veille automatique (D-14) ; s'inscrit dans
  `/run/spotysalon/bouton` (`BOUTON`, compteur `APPUIS`, heure), que lira
  le lecteur de radios (T20).
- Options étudiées : B nouveau service `boutons.py` (deux services à
  coordonner par fichiers pour le réveil et la LED) ; appui sans réveil
  tant que les radios n'existent pas (écarté par le propriétaire).
- Conséquences : `facade.py` v1.2 devient seul propriétaire de GPIO9, 10
  et 22 (G2) ; SPI0 ne doit pas être activé (T13 par SPI1) ; la
  surbrillance est effacée au retour en veille et rappelée au Nano toutes
  les 30 s avec le niveau des LED (perdue s'il redémarre) ; pendant l'envoi
  d'une trame (60 à 200 ms, toutes les 2 s), les boutons ne sont pas lus :
  un appui très bref peut être manqué. Le refus d'une radio pendant une
  lecture Spotify (D-17) relève de T20 : Spotify qui joue implique déjà la
  marche, le réveil ne le gêne pas.

## D-19 — Page web : adresse, enregistrement par systemd, délai de 5 à 120 min ou jamais (complète D-14 à D-16)

- Date : 18 décembre 2026 — Statut : accepté
- Contexte : mise en œuvre de T18 (D-15, D-16). Essai de D-16 le 18 déc.
  2026 : un fichier écrit dans `/media/root-ro` survit au redémarrage, mais
  la couche refuse de repasser en lecture seule après une suppression
  (`09_PIEGES.md`).
- Décision (propriétaire) :
  - adresse **`http://raspotify.local`** (port 80 ; le service reçoit
    seulement le droit d'ouvrir ce port, `CAP_NET_BIND_SERVICE`) ;
  - la page tourne sous `cnuma`, jamais root ; elle dépose les réglages en
    RAM et un **service root séparé, déclenché par systemd** quand ce
    fichier change, les copie sur la carte (remontée, écriture, retour en
    lecture seule vérifié) ; pas de règle `sudo` ;
  - délai de retour en veille réglable **de 5 à 120 minutes, ou
    « jamais »** (plus de veille automatique ; M/A reste disponible) ; 15
    min si le fichier de réglages manque ou est invalide (D-14).
- Options étudiées : port 8080 ; règle `sudo` permettant à la page de
  lancer la copie ; pas d'option « jamais ».
- Conséquences : fichier de réglages `/etc/spotysalon/reglages.json`, jamais
  écrasé par le déploiement ; `facade.py` le relit quand il change.
  Méthode d'écriture (essai du 18 déc. 2026, `09_PIEGES.md`) : écriture
  sûre par renommage, puis vidage du cache avant le retour en lecture
  seule, qui libère la couche ; l'alternance de deux fichiers sans
  suppression n'est pas nécessaire.

## D-22 — Qualité audio Spotify : normalisation coupée, format S32

- Date : 18 décembre 2026 — Statut : accepté (test d'écoute Q2 OK le
  18 déc. 2026)
- Contexte : son de Spotify jugé dégradé sur les passages forts par
  rapport au CD. La normalisation de librespot était active
  (`LIBRESPOT_ENABLE_VOLUME_NORMALISATION=`, méthode dynamique par défaut :
  limiteur à −2 dBFS) et le format de sortie était celui par défaut (S16).
- Décision (propriétaire, appliquée sur le Pi le 18 déc. 2026 depuis une
  autre session, reportée ensuite dans le dépôt) :
  - normalisation de librespot **désactivée** (ligne commentée) ;
  - **`LIBRESPOT_FORMAT=S32`** : le volume logiciel (`softvol`) se calcule
    sans perte de résolution, cohérent avec le mélangeur `dmix` en S32_LE
    de D-20 (`feature/radios`) ;
  - `LIBRESPOT_BITRATE=320` conservé ; **`LIBRESPOT_DEVICE` reste vide** :
    la sortie passe par `/etc/asound.conf` (et le `dmix` de D-20) ;
  - réglage des gains : volume Spotify haut en usage normal, niveau
    d'écoute réglé à l'ampli ; Q2 OK, proportion exacte non relevée.
- Options étudiées : garder la normalisation avec un seuil plus haut ;
  rester en S16.
- Conséquences : les morceaux ne sont plus ramenés à un niveau commun ;
  l'écart de volume entre deux morceaux se corrige au téléphone ou à
  l'ampli. `/etc/raspotify/conf` reste hors déploiement : le fichier du
  dépôt suit le Pi, il ne l'écrase pas. Enregistrement sur la carte
  vérifié par la copie `/media/root-ro/etc/raspotify/conf`.

## D-23 — Ampli commandé aussi par fil, par sa prise « Remote IR Input » (complète D-13)

- Date : 19 décembre 2026 — Statut : remplacé par D-27 (20 décembre 2026)
- Contexte : l'ampli (AVR 235) est posé au-dessus du boîtier ; la LED de D4
  ne l'atteint que par reflet, avec des pertes (échec d'un réveil, poêle à
  bois à proximité). L'AVR 235 a une prise « Remote IR Input » à l'arrière.
  Une seconde LED collée sur la façade (T30, `docs/ir-deux-diodes`) était
  l'autre solution.
- Décision (propriétaire) : le Nano envoie chaque code aussi sur **D7**,
  sans porteuse, vers cette prise (220 Ω, jack 3,5 mm). La LED de D4 reste,
  en secours. Sens du signal réglable sans téléversement (f0, f1, f2,
  gardé en EEPROM), car le format attendu par l'AVR 235 n'est pas
  documenté.
- Raisons : liaison par fil insensible aux reflets, à l'éclairage et aux
  obstacles ; rien de visible en façade ; le capteur de façade reste actif
  (télécommande d'origine). Signal sans porteuse : chaîne Harman Kardon
  (la sortie IR retire la porteuse, manuel de l'AVR 745) et montage publié
  sur l'AVR 320.
- Conséquences : D7 n'est plus libre ; les codes, les séquences et la
  logique de D-13 ne changent pas ; une émission dure le même temps. Si
  l'AVR 235 refuse ce signal dans les deux sens, on revient à T30.

## D-24 — Spotify seulement avec l'heure juste ; chien de garde de librespot

- Date : 19 décembre 2026 — Statut : accepté (tests H OK le 19 déc. 2026,
  fusionnée dans `main` en 1.15.0 ; H4 et H6 restent à faire)
- Contexte : le 19 déc. 2026, librespot a perdu sa liaison avec Spotify
  (`Connection to server closed`, puis `Spirc shut down unexpectedly`) et
  ne l'a jamais retrouvée : `Websocket connection failed` toutes les 6 s,
  processus vivant, donc pas relancé par systemd ; l'appareil ne répondait
  plus dans Spotify. Au même démarrage, l'horloge était partie avec
  environ 14 h de retard : sans RTC et carte en lecture seule (D-09),
  l'heure enregistrée ne suit pas ; librespot avait démarré avant la
  synchronisation (saut d'horloge à 11:18:07, panne à 11:26:54). Le lien
  entre les deux n'est pas prouvé.
- Décision (propriétaire, 19 déc. 2026) :
  - **raspotify ne démarre qu'une fois l'horloge synchronisée**
    (complément `raspotify.service.d/attente-heure.conf`, attente **sans
    limite** : sans internet, Spotify ne marche pas ; l'attente se termine
    seule au retour du réseau). Tant que l'heure n'est pas bonne,
    l'appareil n'apparaît pas dans Spotify : aucune session ne peut s'y
    ouvrir ;
  - **la vague du Nano dure jusque-là** : `facade.py` v1.4 n'envoie aucune
    trame `ETAT` tant que l'heure n'est pas synchronisée et librespot pas
    lancé ; M/A, BP2 à BP4 et la lecture sont **ignorés** pendant ce temps ;
  - nouvelle commande `0x04 ATTENTE` (valeur 1) envoyée à la place, toutes
    les 2 s. Le Nano jusqu'à v1.11 l'ignore (sa vague continue) ; une
    animation propre, **les six LED qui respirent ensemble**, est prévue
    sur le Nano (T34), après la fusion de `feature/ir-filaire` qui modifie
    le même programme ;
  - **chien de garde** (`raspotify-garde.timer`, chaque minute, root) :
    relance raspotify quand au moins 20 échecs `Websocket connection
    failed` en 3 min, dont au moins 5 dans la dernière minute, après 5 min
    de fonctionnement ; 3 relances par heure au plus ;
  - journal persistant : non retenu (A), la carte reste protégée (D-09).
- Options étudiées : attendre la synchronisation par
  `systemd-time-wait-sync` (agit sur tout ce qui suit `time-sync.target`) ;
  plafond de 5 min à l'attente (risque de session bloquée) ; trame `ETAT 2`
  (lue comme « marche » par le Nano actuel : elle allumerait l'ampli) ;
  mise à jour de Raspotify (aucune version proposée par `apt` le 19 déc.
  2026, à revoir avec T22).
- Conséquences : P2 reste vrai pour l'écran et la face avant ; le chien de
  garde est le seul de nos services qui relance raspotify, et seulement
  quand la liaison est déjà perdue (la musique est alors arrêtée). Le
  démarrage de Spotify est retardé d'environ 30 s après la mise sous
  tension (synchronisation relevée 33 s après le démarrage, 19 déc. 2026).
  Sans internet au démarrage, le boîtier reste dans son animation
  d'attente, sans réaction aux boutons.

## D-25 — L'écran montre les phases du démarrage, puis la veille (complète D-12)

- Date : 19 décembre 2026 — Statut : accepté (H10 à H12 OK le 19 déc.
  2026, fusionnée dans `main` en 1.15.0)
- Contexte : avec D-24, le démarrage attend le réseau, l'heure puis
  Spotify ; écran noir pendant tout ce temps (D-12), rien ne dit ce qui
  est attendu.
- Décision (propriétaire, 19 déc. 2026) : l'écran est allumé pendant le
  démarrage et dit ce qui est attendu, puis s'éteint en veille comme avant :
  - `lcd-splash` v1.3, au plus tôt : `Demarrage` / `Systeme...` ;
  - `facade.py` v1.5 écrit `ETAT=attente` et `PHASE=reseau|heure|spotify`
    dans `/run/spotysalon/etat` ; `lcd-watcher` v1.6 affiche ligne 1
    `Demarrage` et le temps depuis la mise sous tension (`m:ss`), ligne 2
    `Attente reseau`, `Attente heure` ou `Lance Spotify...` ;
  - fin de l'attente : `Pret, en veille` pendant 2 s, puis écran noir et
    rétroéclairage éteint (D-11) ; le splash de version reste au premier
    réveil (D-12) ;
  - un redémarrage de `facade` avec le Pi déjà prêt ne repasse pas par ces
    écrans.
- Options étudiées : garder l'écran noir (D-12) ; montrer la version
  pendant le démarrage (gardée au premier réveil).
- Conséquences : D-12 reste vraie pour la face avant (veille, ampli
  éteint) ; seul l'écran s'allume quelques dizaines de secondes à la mise
  sous tension. Réseau : route par défaut IPv4 présente
  (`/proc/net/route`) ; heure : `/run/systemd/timesync/synchronized`.

## D-26 — Le chien de garde relance aussi après « Spirc shut down unexpectedly » (complète D-24)

- Date : 19 décembre 2026 — Statut : accepté (H13 et H14 OK le 19 déc.
  2026, fusionnée dans `main` en 1.16.0 ; H15 à la prochaine panne)
- Contexte : le 19 déc. 2026 à 17:22:50, librespot a de nouveau perdu sa
  liaison (`Connection to server closed`, puis `Spirc shut down
  unexpectedly` à 17:24:56). Cette fois, un seul `Websocket connection
  failed`, puis plus rien : la panne est restée muette. Le seuil de D-24
  (20 échecs en 3 min) n'a jamais été atteint et `raspotify-garde` v1.0
  n'a pas relancé raspotify ; la musique s'est arrêtée, l'écran est resté
  sur le dernier morceau à 0:00, le Pi n'a pas redémarré. Le journal ne
  garde que les avertissements et les erreurs : aucun message ne dit que
  librespot s'est repris.
- Décision : `raspotify-garde` v1.1 garde le signe de D-24 (signe A) et en
  ajoute un second (signe B) : **`Spirc shut down unexpectedly` écrit par le
  processus librespot en cours** (filtre `_PID` sur le `MainPID` de
  raspotify : une panne d'avant une relance ne compte plus), il y a plus de
  **60 s**. Pas de délai de 5 min après le démarrage pour ce signe : il
  n'apparaît qu'en panne. Même limite : 3 relances par heure au plus,
  écrites dans le journal.
- Options étudiées : se fier à l'état de la sortie ALSA (`state: RUNNING`)
  pour ne pas relancer une lecture qui aurait repris (écarté : librespot
  peut garder la sortie ouverte, l'état ne prouve pas que Spotify répond) ;
  relancer sur `Connection to server closed` seul (écarté : librespot peut
  s'en remettre, Spirc tombe environ 2 min plus tard s'il n'y arrive pas).
- Conséquences : la musique revient environ 1 à 2 min après la chute de
  Spirc (60 s de grâce, puis la passe suivante du timer), il faut relancer
  la lecture depuis le téléphone. Si librespot se reprenait seul après la
  chute de Spirc, il serait relancé quand même : coupure de quelques
  secondes, acceptée.

## D-27 — Ampli commandé par une seconde LED sur sa façade ; liaison filaire abandonnée (remplace D-23)

- Date : 20 décembre 2026 — Statut : accepté
- Contexte : D-23 essayée le 20 déc. 2026 : l'ampli ne réagit ni en f1 ni
  en f2. Le signal de D7 a la forme, les niveaux et les durées de la sortie
  IR OUT d'un lecteur DVD Harman Kardon, mesurée à l'oscilloscope. Le câble
  de mesure branché directement entre ce DVD et la prise « Remote IR
  Input » ne commande pas l'ampli non plus, et rien ne sort de la prise
  IR OUT de l'ampli (repère 4) quand on utilise la télécommande (retour du
  propriétaire) :
  l'entrée filaire de cet AVR 235 est hors service.
- Décision (propriétaire) : repli sur T30, une seconde LED infrarouge posée
  sur la façade de l'ampli, près de son récepteur. Elle fonctionne « plutôt
  très bien » (propriétaire, 20 déc. 2026).
- Conséquences : T31 abandonnée. Le code de D7 reste dans le Nano v1.12
  (f1 enregistré en EEPROM), sans effet tant que rien n'est branché sur
  D7 ; gardé tel quel (propriétaire, 20 déc. 2026), ni retiré ni passé en f0. Le montage de la
  seconde LED est décrit sur `docs/ir-deux-diodes` (`ir_diode_deportee.svg`,
  tests I10 et I11), branche à fusionner.
