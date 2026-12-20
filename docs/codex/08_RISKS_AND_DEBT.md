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
| R10 | Page de réglage sans mot de passe (D-15) : une personne ou un appareil du réseau de la maison change les réglages | Délai de veille ou stations modifiés ; un lien de flux inattendu joué par la radio (T20) | Réseau de la maison seulement, port 80 non ouvert sur la box (D-15) ; service sous `cnuma` sans droit root ; valeurs contrôlées deux fois (page, puis copie root) ; envoi depuis une autre page web refusé (`Origin`) ; mot de passe à reconsidérer à l'usage ; depuis D-21, la page fait aussi lire par le Pi (`mpg123 -t`, 12 s au plus) les liens `http(s)` qu'on lui soumet ; depuis T38 (D-29), la page d'accueil règle aussi le volume du DAC (groupe `audio`, 0 à 127 contrôlé) et lance ou arrête les radios comme la face avant (réveil du boîtier et de l'ampli) : `/etat`, `/volume` et `/bouton` exigent l'en-tête `X-SpotySalon` (une autre page web ne peut pas l'ajouter), la façade ne prend que BP2 à BP4 ou « arret », demande de plus de 10 s ignorée | Ouvert |
| R11 | Copie des réglages sur la carte (D-16, D-19) : coupure pendant l'écriture, ou couche réelle restée ouverte en écriture | Réglages perdus ; protection D-09 affaiblie jusqu'au redémarrage | Écriture sûre (temporaire, `fsync`, renommage) ; cache vidé avant de refermer (`09_PIEGES.md`), retour en lecture seule vérifié, 5 essais ; échec écrit dans le journal et affiché sur la page (« redémarrer le Pi ») | Ouvert |
| R12 | Chien de garde de librespot (D-24) qui relance raspotify à tort | Musique coupée | Relance seulement après 2 min d'échecs continus de liaison (musique déjà arrêtée), jamais dans les 5 min après un démarrage, ou 60 s après `Spirc shut down unexpectedly` du librespot en cours (D-26) ; 3 fois par heure au plus ; chaque relance écrite dans le journal (`journalctl -u raspotify-garde`) | Ouvert |
| R13 | Pas d'internet au démarrage : raspotify attend l'heure sans limite (D-24) | Boîtier en attente, boutons sans effet, jusqu'au retour du réseau | Choix du propriétaire (Spotify inutilisable sans internet) ; reprise automatique à la synchronisation ; à revoir si une source locale (radio T20 hors ligne) arrive | Ouvert |

| R12 | Mélangeur `dmix` dans la chaîne de Spotify (T20, D-20) | Son dégradé, craquements ou Spotify muet ; ou radio qui occupe le DAC sans mélangeur et fait planter librespot (`09_PIEGES.md`) | Essai en RAM du 18 déc. 2026 : Spotify et radio mêlés sans erreur ; Spotify lancé pendant la radio sans erreur (R10 OK le 20 déc. 2026) ; `radio.py` refuse de jouer sans `dmix` dans `asound.conf` ; retour arrière `asound.conf.avant-dmix` (`05_BUILD_AND_TEST.md`) ; D-28 : Spotify laissé muet si `radio.py` plante pendant une radio : remis à 100 % au redémarrage du service (3 s, `Restart=always`) et toutes les 10 s sans radio | Ouvert |
| R13 | Flux radio lus depuis internet par `mpg123` (lien saisi sur la page, R10) | Flux inattendu joué ; faille du décodeur MP3 exploitée par un flux piégé | `radio.service` sous `cnuma`, `NoNewPrivileges`, `ProtectSystem=strict`, `ProtectHome` ; liens limités à `http(s)` (page) ; `mpg123` du paquet Debian, mis à jour avec le système | Ouvert |

## Surfaces exposées

| Surface | Protocole | Authentification | Document |
|---|---|---|---|
| Spotify Connect (librespot) | découverte mDNS + port local | appairage Spotify | paquet `raspotify` |
| SSH du Pi | TCP 22, réseau local | compte `cnuma` | hors dépôt |
| Flux radio (`radio.service`, `mpg123`) | HTTP ou HTTPS **sortant** vers le lien de la station, seulement pendant une radio ; aucun port ouvert | sans objet | D-20, R13 |
| Page de réglage (`reglages-web.service`) | HTTP, TCP 80, IPv4 et IPv6, réseau local (`http://raspotify.local`) | aucune (D-15, R10) | D-15, D-19, `05_BUILD_AND_TEST.md` |

## Dette technique

| ID | Dette | Raison | Échéance |
|---|---|---|---|
| DT1 | `lcd_daemon.py`, `lcd-marquee.py`, `lcd-daemon.service` et `/usr/local/bin/librespot` 0.7.1 restent sur le Pi sans usage | ménage après stabilisation | T09 |
