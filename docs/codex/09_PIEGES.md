# 09 — Pièges connus

Liste unique des pièges rencontrés, valable d'un chat à l'autre (G14). Un piège
découvert s'ajoute ici, dans le même commit que sa correction ; un checkpoint
n'en recopie aucun. Un piège qui ne vaut plus est barré, avec sa date.

## Raspotify / librespot

- **`/etc/raspotify/conf` lisible par root seulement** (17 déc. 2026) : un
  `grep` sans `sudo` échoue en silence si sa sortie d'erreur est masquée, et
  on croit la configuration vide. Toujours `sudo grep`.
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

## Écran

- **Utilisateur `pi` inexistant** (17 déc. 2026) : une unité copiée d'un
  tutoriel avec `User=pi` échoue en `217/USER` et redémarre en boucle ;
  l'utilisateur du Pi est `cnuma`.

## Fichiers et outils

- **Fins de ligne Windows** : un script écrit sur le PC avec des CRLF casse
  bash et systemd sur le Pi ; `.gitattributes` impose LF (P5).
- **Accents dans les scripts PowerShell** (17 déc. 2026) : Windows
  PowerShell 5.1 lit un `.ps1` en UTF-8 sans BOM comme du texte ANSI ; les
  accents des messages deviennent illisibles, voire cassent l'analyse. Les
  scripts de `tools/*.ps1` restent en ASCII.
