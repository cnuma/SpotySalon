# 09 — Pièges connus

Liste unique des pièges rencontrés, valable d'un chat à l'autre (G14). Un piège
découvert s'ajoute ici, dans le même commit que sa correction ; un checkpoint
n'en recopie aucun. Un piège qui ne vaut plus est barré, avec sa date.

## Raspotify / librespot

- **`/etc/raspotify/conf` lisible par root seulement** (17 déc. 2026) : un
  `grep` sans `sudo` échoue en silence si sa sortie d'erreur est masquée, et
  on croit la configuration vide. Toujours `sudo grep`. Le dossier
  `/etc/raspotify` lui-même est réservé à root (18 déc. 2026) : `cd` et
  `stat` y échouent ; passer le chemin complet à `sudo <commande>`.
- **Ne jamais régler `LIBRESPOT_DEVICE=hw:…`** (18 déc. 2026, D-22) : la
  sortie contourne `/etc/asound.conf`, donc le `dmix` de D-20, et
  librespot s'arrête si la radio occupe le DAC. Laisser la ligne
  commentée.
- **umask 077 de Raspotify** (17 déc. 2026) : les fichiers créés par le hook
  (lancé par librespot) ne sont lisibles que par leur propriétaire ; le
  watcher (`cnuma`) lit un fichier vide et affiche `Vol:000 --:--`. Corrigé
  par `umask 022` dans le hook v1.4 (P3).
- **Temps restant qui recule (hook v1.3)** (17 déc. 2026) : tout événement
  sans `POSITION_MS` (volume, préchargement…) réécrivait l'ancienne position
  avec l'heure du moment ; au changement de morceau, l'ancienne position était
  gardée. Corrigé dans le hook v1.4 (position estimée reportée, remise à 0).
- **Deux librespot** (17 déc. 2026) : `librespot --version` dans le terminal
  donne celui de `/usr/local/bin` (0.7.1, compilé à la main), alors que le
  service lance `/usr/bin/librespot` (0.8.0, paquet). Toujours donner le
  chemin complet.
- **Sortie passée sur un autre appareil** (17 déc. 2026) : librespot envoie
  `session_disconnected` puis `stopped`, sans effacer le morceau ; le hook
  v1.4 et le watcher v1.3 continuent d'afficher le dernier morceau (T12,
  D-08). Les événements reçus se lisent dans `/run/librespot/nowplaying.txt`.
- **Raspotify arrêté ou redémarré** (17 déc. 2026) : librespot n'envoie
  aucun événement (`stopped` absent) ; `meta.env` reste en `STATE=playing`
  et le watcher décompte jusqu'à `-0:00` (T12).

- **Liaison Spotify perdue, librespot vivant** (19 déc. 2026, librespot
  0.8.0) : après `Connection to server closed` puis `Spirc shut down
  unexpectedly`, librespot réessaie sans fin (`Websocket connection
  failed … close_notify` toutes les 6 s) ; le processus vit, donc
  `systemctl status` dit `active (running)` et systemd ne relance rien,
  mais l'appareil ne répond plus dans Spotify. Remède :
  `sudo systemctl restart raspotify` ; automatique depuis D-24
  (`raspotify-garde`). **La panne peut aussi être muette** (19 déc. 2026,
  17:24) : un seul échec websocket, puis plus rien dans le journal ; seul
  `Spirc shut down unexpectedly` la signale (D-26). Pour la voir, ne pas
  filtrer sur `-p warning` en enlevant les lignes `context info` : lire
  `journalctl -u raspotify -b` en entier.
- **DJ de Spotify non pris en charge** (18 déc. 2026) : avec la playlist DJ
  (`automix.mode: radio`), librespot 0.8.0 ne charge pas la suite
  (`Invalid state { the provided context has no tracks }`, puis
  `failed filling up next_track`) : la lecture s'arrête au changement de
  morceau, librespot reste vivant ; il faut ramener la lecture sur le
  téléphone puis la renvoyer. Aucun problème avec une playlist ordinaire
  (propriétaire). Ce n'est pas une panne du boîtier (T22).
- **DAC occupé au démarrage d'une lecture : librespot s'arrête** (18 déc.
  2026, T20) : DAC tenu par un autre programme (`aplay` de silence),
  lecture lancée du téléphone : `snd_pcm_open` « Device or resource busy »,
  `PlayerInternal poll: Invalid PlayerState`, librespot sort en erreur et
  systemd relance Raspotify 12 s plus tard ; le téléphone perd l'appareil.
  En pause, librespot libère bien le DAC (`hw_params` : `closed`). Tout
  second lecteur passe donc par le mélangeur `dmix` (D-20).

## Écran

- **Utilisateur `pi` inexistant** (17 déc. 2026) : une unité copiée d'un
  tutoriel avec `User=pi` échoue en `217/USER` et redémarre en boucle ;
  l'utilisateur du Pi est `cnuma`.

- **Écran ST7701S « SPI+RGB »** (17 déc. 2026) : ses broches SDA / SCL sont
  la liaison SPI 3 fils de configuration, pas de l'I2C ; le ST7701S n'a pas
  de mémoire d'image et doit recevoir l'image en continu par le bus RGB
  parallèle (sortie DPI du Pi, broches GPIO 0 à 19 environ, I2C compris).

## Système

- **`get_throttled` garde la trace jusqu'au redémarrage** (17 déc. 2026) :
  les bits `0x10000` (sous-tension) et `0x40000` (ralentissement) restent à 1
  jusqu'au démarrage suivant ; ils ne disent pas quand. L'heure se lit dans
  `journalctl -k | grep -i voltage`.
- **Journal non persistant** (17 déc. 2026) : `journalctl -b -1` ne donne
  rien ; après un redémarrage (voulu ou coupure), les messages d'avant sont
  perdus. `last -x reboot shutdown` montre au moins si l'arrêt était propre.
- **Horloge en retard à chaque démarrage** (19 déc. 2026) : pas de RTC, et
  la carte en lecture seule (D-09) garde l'heure enregistrée lors de la
  protection ; le Pi démarre donc avec un retard qui grandit (14 h le
  19 déc.), corrigé par `systemd-timesyncd` environ 30 s plus tard.
  Conséquences : `systemctl status` annonce un service lancé « depuis
  14 h » alors que le Pi vient de démarrer, et `journalctl --list-boots`
  date le démarrage de la veille. L'heure réelle du démarrage se lit dans
  `uptime`. raspotify attend la synchronisation depuis D-24.

- **`findmnt` avec plusieurs chemins** (17 déc. 2026) : `findmnt / /tmp` lit
  le premier comme source et le second comme point de montage, et ne trouve
  rien ; un chemin par appel.
- **Protection lecture seule active** (17 déc. 2026) : tout ce qui est écrit
  (fichier installé, réglage) va dans la surcouche en RAM et disparaît au
  redémarrage ; `deploy-install.sh` v1.1 refuse donc d'installer. Ouvrir
  l'écriture d'abord (`05_BUILD_AND_TEST.md`, T15). Pour savoir si une
  modification sous `/etc` est vraiment sur la carte, lire sa copie dans
  `/media/root-ro/…` (18 déc. 2026, D-22) : `/etc` montre la surcouche.
- **`disable_bootro` refusé sous la surcouche** (17 déc. 2026, S11) : avec
  `/` en overlay, `raspi-config nonint disable_bootro` affiche « Overlay in
  use; cannot update fstab » et ne fait rien ; `disable_overlayfs` passe.
  Ouvrir la partition de démarrage seulement après le redémarrage qui retire
  la surcouche (`05_BUILD_AND_TEST.md`).
- **« Last login » figé sous la surcouche** (17 déc. 2026) : les connexions
  faites protection active sont notées en RAM et perdues au redémarrage ;
  « Last login » montre la dernière connexion faite protection ouverte.
- **Couche réelle impossible à refermer après une suppression** (18 déc.
  2026, essai de D-16) : `mount -o remount,rw /media/root-ro`, création
  d'un fichier, `remount,ro` : OK, le fichier est visible tout de suite
  par `/` et survit au redémarrage. Mais après avoir **supprimé** dans
  `/media/root-ro` un fichier déjà lu par `/` (la surcouche garde une
  référence à l'ancien fichier), `remount,ro` refuse (« mount point is
  busy ») et la couche reste en écriture. Même risque pour une écriture
  atomique par renommage, qui supprime l'ancien fichier. Vérifié le même
  jour : vider le cache des répertoires (`sync`, puis `echo 2 >
  /proc/sys/vm/drop_caches`) libère la référence, et `remount,ro` passe ;
  `reglages.py` le fait avant chaque refermeture. Sinon, redémarrer
  referme la couche.

## Fichiers et outils

- **Fins de ligne Windows** : un script écrit sur le PC avec des CRLF casse
  bash et systemd sur le Pi ; `.gitattributes` impose LF (P5).
- **Accents dans les scripts PowerShell** (17 déc. 2026) : Windows
  PowerShell 5.1 lit un `.ps1` en UTF-8 sans BOM comme du texte ANSI ; les
  accents des messages deviennent illisibles, voire cassent l'analyse. Les
  scripts de `tools/*.ps1` restent en ASCII.
- **`$` dans une commande `ssh "…"` lancée depuis PowerShell** (17 déc.
  2026) : PowerShell développe `$(…)` et `$VAR` entre guillemets doubles avant
  l'envoi (`\` n'y échappe rien) ; la commande arrive vide sur le Pi. Écrire
  les commandes sans `$` (`find`, `pgrep`), ou l'échapper par l'accent grave
  (`` `$ ``).

- **Long bloc collé dans le terminal SSH, tronqué** (18 déc. 2026, essai
  de `dmix`) : un bloc `bash <<'EOF'` d'une quarantaine de lignes est
  arrivé amputé de sa fin (lignes mêlées à l'écho), et le script s'est
  arrêté au milieu sans message. Au-delà d'une vingtaine de lignes, livrer
  un script dans `tools/pi/`, copié par `scp` puis lancé.

## Arduino Nano

- **Alimenter le Pi dès le démarrage du Nano le bloque** (18 déc. 2026) :
  D2 à 1 à la première instruction, l'appel de courant du Pi (IRF4905 fermé
  d'un coup sur ses condensateurs) fige le Nano, sans redémarrage ; rien ne
  tourne jusqu'à un appui sur reset (constaté sur le 168 et sur des clones
  328). Le programme v1.2 alimente le Pi à la fin du chenillard, environ 3 s
  après la mise sous tension : démarrage seul confirmé (F2). Pour un test de
  mise sous tension, débrancher l'USB : branché, le PC garde le Nano alimenté.
- **Nano figé à chaque mise sous tension après des soudures sur la carte
  d'interface** (20 déc. 2026) : après l'ajout de la connectique de D7 et
  la reprise du fil de D4 (dessoudé), plus aucun démarrage à froid (ni
  chenillard, ni Pi) ; un appui sur reset relance tout. Même blocage avec
  deux Nano (168 puis 328) et deux programmes (v1.12 puis v1.10, qui avait
  passé H3) : programme hors de cause. Le journal des redémarrages le
  montre : aucune ligne pour l'essai à froid, puis une ligne `mise sous
  tension reset` à l'appui sur reset (le programme n'avait pas tourné
  entre les deux, sinon il aurait effacé `PORF`). Revenu après reprise du
  câblage ; soudure sèche suspectée par le propriétaire, non localisée.
  À la prochaine apparition : débrancher la carte de la LED infrarouge,
  puis la connectique de D7, et chercher un pont près de RST, GND, 5V.
- **Restaurer une sauvegarde complète du flash échoue et bloque le
  chargeur** (20 déc. 2026) : l'image lue par `flash:r` couvre toute la
  mémoire, chargeur compris (16 Ko sur le 168, chargeur dans les 2 derniers
  Ko) ; `flash:w` de cette image s'arrête à 99 % (`programmer is not
  responding`), puis le chargeur ne répond plus (`not in sync`), même
  après coupure : n'écrire que la zone du programme (adresses sous
  `0x3800` sur le 168, `0x7800` sur le 328).
- **Ouvrir le port série redémarre parfois le Nano même avec `DtrEnable` à
  faux** (20 déc. 2026, CH340, PowerShell) : contrairement à
  `05_BUILD_AND_TEST.md`, une ouverture a redémarré le Nano, donc coupé le
  Pi ; considérer que toute ouverture du port coupe le Pi.
- **IRremote émet sur D3, prise par la LED de BP1** (18 déc. 2026) : sur
  l'ATmega168/328, la bibliothèque produit la porteuse par le Timer2 sur D3,
  qui cadence aussi la LED de M/A (D11). Le programme v1.10 produit la
  porteuse lui-même sur D4, par une boucle de durée fixe : sa durée dépend du
  code machine produit par le compilateur (28 cycles de boucle relevés au
  désassemblage, qui faisaient 36,4 kHz au lieu de 38 avant correction) ;
  la recompter après un changement d'avr-gcc (`05_BUILD_AND_TEST.md`).
- **Ouvrir le port série redémarre le Nano** (DTR), donc coupe le Pi (R9) :
  le moniteur de l'IDE le fait ; `System.IO.Ports.SerialPort` avec
  `DtrEnable` à faux, non.
- **Vérifier l'entrée de l'appareil avec un signal connu avant de mettre en
  cause son propre montage** (20 déc. 2026, D-27) : la prise « Remote IR
  Input » de l'AVR 235 était hors service ; deux formats (f1, f2), des
  mesures au multimètre et à l'oscilloscope ont précédé l'essai décisif :
  la sortie IR OUT d'un autre appareil Harman Kardon branchée directement,
  sans effet non plus. Pour toute liaison filaire, faire cet essai en
  premier.

## Méthode / Git

- **Deux sessions d'agent dans le même dossier de travail** (18 déc. 2026) :
  une session commite sur la branche que l'autre vient de sortir (commit T25
  `8822a3d` arrivé sur `docs/decisions-web-radios`, annulé par un commit
  inverse) ; un `git commit -a` peut aussi emporter les fichiers de l'autre.
  Une session par dossier : `git worktree add ../SpotySalon-<sujet> <branche>`
  pour la seconde ; avant chaque commit, `git status` et `git show --stat`.
- **Suppression de branche enchaînée après une fusion** (18 déc. 2026) :
  `git merge … && git push …; git branch -d <branche> && git push origin
  --delete <branche>` : la fusion échoue sur un conflit (l'autre session
  avait fusionné dans `main` entre-temps), mais le `;` laisse passer la
  suppression, locale et distante (`git branch -d` accepte une branche
  fusionnée dans sa copie distante). Branche restaurée depuis son commit.
  Supprimer seulement après `git merge-base --is-ancestor <branche>
  origin/main`, dans une commande à part.
- **Numéros pris en parallèle sur deux branches** (20 déc. 2026) :
  `feature/radios` avait créé D-22, D-23 et T30 pendant que `main` les
  attribuait à d'autres sujets ; renumérotés D-28, D-29 et T38 à la
  fusion, dans le code comme dans la documentation. Un numéro de décision
  ou de sujet créé sur une branche est inscrit tout de suite comme
  « pris » dans l'en-tête de `02_DECISIONS.md` ou de `TODO.md` sur `main`.
- **Déploiements croisés depuis deux branches** (20 déc. 2026) :
  `deploy.ps1` lancé depuis une branche installe ses propres versions des
  fichiers communs (`facade.py`, `lcd-watcher.py`) et efface celles de
  l'autre branche déjà déployée ; `-Verifier` depuis `main` le montre.
  Après une fusion, redéployer `main`.
- **`git merge -F -` ne lit pas l'entrée standard** (20 déc. 2026) :
  contrairement à `git commit -F -`, `git merge` répond « could not read
  file '-' » et ne fusionne rien ; passer le message par un fichier
  (`-F <fichier>`). Ne pas enchaîner la poussée vers `main` sur la
  fusion avec `;` : avec `&&`, rien n'est parti.
- **Lettre de tests déjà prise par les invariants** (20 déc. 2026) : P
  désigne les invariants du boîtier (P1 à P6, `03_INVARIANTS.md`) ; les
  tests de la page d'accueil ont pris U. Avant de créer une série du
  cahier, vérifier que la lettre n'est ni une série existante ni un
  préfixe d'invariant (G, P).
