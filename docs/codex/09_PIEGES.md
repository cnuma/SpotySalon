# 09 — Pièges connus

Liste unique des pièges rencontrés, valable d'un chat à l'autre (G14). Un piège
découvert s'ajoute ici, dans le même commit que sa correction ; un checkpoint
n'en recopie aucun. Un piège qui ne vaut plus est barré, avec sa date.

## Raspotify / librespot

- **`/etc/raspotify/conf` lisible par root seulement** (17 déc. 2026) : un
  `grep` sans `sudo` échoue en silence si sa sortie d'erreur est masquée, et
  on croit la configuration vide. Toujours `sudo grep`.
- **Deux librespot** (17 déc. 2026) : `librespot --version` dans le terminal
  donne celui de `/usr/local/bin` (0.7.1, compilé à la main), alors que le
  service lance `/usr/bin/librespot` (0.8.0, paquet). Toujours donner le
  chemin complet.

## Fichiers et outils

- **Fins de ligne Windows** : un script écrit sur le PC avec des CRLF casse
  bash et systemd sur le Pi ; `.gitattributes` impose LF (P5).
