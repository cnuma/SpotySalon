# 04 — Règles de développement

## Organisation des fichiers

- `rootfs/` : arborescence des fichiers installés sur le Pi, à leur chemin
  réel (`rootfs/usr/local/bin/lcd-watcher.py` → `/usr/local/bin/lcd-watcher.py`).
  Seul ce qui est installé sur le Pi y figure.
- `tools/` : outils lancés sur le PC (contrôles, déploiement).
- `tools/pi/` : outils ponctuels lancés à la main sur le Pi (diagnostic), jamais
  installés.
- `tools/nano/` : programmes ponctuels pour l'Arduino Nano (diagnostic), un
  dossier par croquis (nom du dossier = nom du `.ino`).
- `nano/` : programme permanent du Nano (T16), téléversé depuis le PC, jamais
  installé sur le Pi ; `nano/origine/` : image du programme d'origine.
- `docs/` : documentation (`docs/START_HERE.md`).

## Scripts

- En-tête obligatoire : projet, chemin d'installation, version propre du
  script, signature `#cNumaProd`, journal des modifications.
- Shell : `#!/usr/bin/env bash`, `set -u` au minimum ; le hook librespot ne
  sort jamais en erreur (P2).
- Python : Python 3 du système ou de `/opt/lcd-venv` pour ce qui utilise
  RPLCD ; pas de `pip install` dans le Python du système (Bookworm l'interdit).
- Boucles : sommeil entre deux passes (G1) ; écritures I2C seulement quand le
  contenu de l'écran change.
- Texte affiché : passé par `unidecode` (l'écran HD44780 n'a pas d'accents).

## Services systemd

- Une unité par service, dans `rootfs/etc/systemd/system/`.
- `User=cnuma` et groupes nécessaires (`i2c`, `gpio`) plutôt que root, sauf
  besoin justifié.
- `Restart=always` avec `RestartSec` pour les services permanents.
- Configuration de Raspotify : seulement dans `/etc/raspotify/conf`, jamais
  dans l'unité du paquet (écrasée aux mises à jour).

## Sécurité

- Aucun port réseau ouvert par nos services sans ligne au registre
  `08_RISKS_AND_DEBT.md`.
- Aucun identifiant Spotify dans le dépôt (G9).

## Encodage

- UTF-8 sans BOM, fins de ligne LF (P5) ; indentation de 4 espaces en Python,
  2 espaces en shell.
