# 08 — Risques, surfaces exposées et dette technique

Toute nouvelle surface (port réseau, jeton d'API, accès distant) et toute
dette introduite volontairement ajoute une ligne avant fusion.

## Risques

| ID | Risque | Impact | Mesure / plan B | État |
|---|---|---|---|---|
| R1 | Sous-tension (déjà vécue) | Coupures de son, plantages, carte SD abîmée | Alimentation Mean Well 5 A, réglée à 5,18 V le 17 déc. 2026 (aucune sous-tension au démarrage suivant, E3) ; contrôle `get_throttled` après plusieurs jours (E2, T08) | Ouvert |
| R2 | Secret ou adresse publiés dans le dépôt public | Accès au réseau ou au compte Spotify | G9 ; relecture des fichiers récupérés du Pi avant commit | Ouvert |
| R3 | Mise à jour du paquet `raspotify` | Unité ou options modifiées, hook plus appelé | Réglages seulement dans `/etc/raspotify/conf` ; test A1 après chaque mise à jour | Ouvert |
| R4 | Le hook bloque ou plante | Retard ou perte d'événements dans librespot | P2 : `exit 0`, verrou avec délai (`flock -w 2`) | Ouvert |
| R5 | Fichier modifié à la main sur le Pi, absent du dépôt | Perte au prochain déploiement, divergence | P1 ; comparaison Pi/dépôt avant chaque déploiement | Ouvert |
| R6 | Encodeur alimenté en 5 V (module type KY-040) | GPIO détruite, même encodeur inactif | P6 ; contrôle C2 tant que le module reste câblé (D-06) | Ouvert |
| R7 | Morceaux téléchargés dans `/tmp` (`TMPDIR=/tmp`) si `/tmp` est sur la carte SD | Usure de la carte SD | `/tmp` en RAM par `tmp.mount` (T11, tests S1 à S5 OK le 17 déc. 2026) | Fermé (1.8.0) |
| R8 | Coupure brutale de l'alimentation du Pi par l'Arduino Nano (IRF4905), sans arrêt du système | Carte SD ou système de fichiers abîmés si une écriture est en cours | Moins d'écritures depuis T11 ; carte SD écrite seulement lors des mises à jour (D-09, T15) | Ouvert |
| R9 | Redémarrage du Nano (téléversement, port série ouvert avec DTR, plantage) : D2 retombe | Pi coupé quelques secondes, musique coupée | Protection lecture seule (D-09) ; pas de chien de garde sur le Nano ; lecture du port série sans DTR (`05_BUILD_AND_TEST.md`) | Ouvert |

## Surfaces exposées

| Surface | Protocole | Authentification | Document |
|---|---|---|---|
| Spotify Connect (librespot) | découverte mDNS + port local | appairage Spotify | paquet `raspotify` |
| SSH du Pi | TCP 22, réseau local | compte `cnuma` | hors dépôt |

## Dette technique

| ID | Dette | Raison | Échéance |
|---|---|---|---|
| DT1 | `lcd_daemon.py`, `lcd-marquee.py`, `lcd-daemon.service` et `/usr/local/bin/librespot` 0.7.1 restent sur le Pi sans usage | ménage après stabilisation | T09 |
