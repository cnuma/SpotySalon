# 02 — Décisions

Format : contexte, décision, options étudiées, justification, conséquences,
date, statut (proposé, accepté, remplacé, abandonné). Une décision acceptée
ne se modifie pas en silence : elle est remplacée par une nouvelle décision
qui cite la précédente. Prochain numéro : D-09.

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
