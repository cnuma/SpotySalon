# SpotySalon — boîtier Spotify Connect pour l'ampli du salon

Boîtier maison qui rend un ampli hi-fi non connecté compatible Spotify Connect :

- **Raspberry Pi 3B** sous Raspberry Pi OS, **Raspotify** (librespot) comme
  récepteur Spotify Connect ;
- **DAC USB** (carte ALSA « D10s », modèle exact à confirmer) vers l'ampli ;
- **écran LCD 16×2** (I2C) : morceau en cours, artiste, temps restant, volume ;
- **encodeur rotatif avec bouton** : câblé, non activé (D-06) ; volume et pause
  se règlent au téléphone.

Le boîtier succède au projet Volumio
[`cnuma/volumioCase`](https://github.com/cnuma/volumioCase) (2021-2022).

## État

Lecture et écran en service. Voir `docs/TODO.md`.

## Documentation

| Document | Contenu |
|---|---|
| `docs/codex/00_CONTEXT.md` | Matériel, logiciels, chaîne d'affichage, fichiers sur le Pi |
| `docs/codex/02_DECISIONS.md` | Décisions |
| `docs/START_HERE.md` | Point d'entrée et ordre de lecture |
| `docs/technique/` | Référentiel technique (en rédaction) |
| `docs/TODO.md` | Reste à faire, par priorité |
| `docs/CAHIER_DE_TESTS.md` | Recette et résultats |
| `AGENTS.md` | Règles de travail (humain ou agent) |
