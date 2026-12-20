# Référentiel technique — SpotySalon

Description du boîtier **tel qu'il est sur `main`**, pour le comprendre,
le réparer ou le faire évoluer sans relire l'historique du projet. Lecteurs
visés : le propriétaire plus tard, un autre développeur, un agent.

Ce référentiel décrit ; il ne décide pas. En cas d'écart, la référence
reste, dans l'ordre : les fichiers de `rootfs/` et `nano/`, puis les
documents de `docs/codex/` (`docs/START_HERE.md`, « Source de vérité »).
Chaque page renvoie au document de référence de son sujet plutôt que de le
recopier (G14).

## Sommaire

| Page | Contenu | État |
|---|---|---|
| [01_ARCHITECTURE.md](01_ARCHITECTURE.md) | Vue d'ensemble : chaînes audio, affichage, face avant, alimentation ; services et propriétaires des ressources | rédigée |
| [02_MATERIEL.md](02_MATERIEL.md) | Carte d'interface, alimentations, brochage du Pi et du Nano, carte infrarouge, schémas | rédigée, avec photos ; schéma de 2022 attendu |
| [03_LOGICIEL.md](03_LOGICIEL.md) | Fiche par composant : hook, `lcd-watcher`, `lcd-splash`, `facade`, page de réglage, radios, chien de garde, attente de l'heure, programme du Nano ; fichiers d'état en RAM | rédigée |
| [04_FONCTIONNEMENT.md](04_FONCTIONNEMENT.md) | États veille / marche, mise sous tension, radios en direct, liaison Pi → Nano, ampli par infrarouge, cas particuliers | rédigée |
| [05_EXPLOITATION.md](05_EXPLOITATION.md) | Mise à jour du Pi, du Nano et du système, retour arrière, réinstallation complète, diagnostic | rédigée ; étapes de réinstallation « à écrire » |
| [06_EVOLUTION.md](06_EVOLUTION.md) | Ressources libres, points d'extension (boutons, page, radios, T13, T19, T38, encodeur), ajout d'un fichier, liste de contrôle avant fusion | rédigée |

## Tenue à jour

État décrit : `main` en version 1.18.0 (20 déc. 2026).

- Une évolution qui change ce qui est décrit ici met à jour la page dans le
  même commit (G12), au même titre que `00_CONTEXT.md`.
- Seul l'état courant figure ici : dates, essais et tests restent dans les
  documents de `docs/codex/`, le cahier de tests et les checkpoints.
- Une valeur calculée ou supposée est marquée comme telle ; une mesure cite
  `00_CONTEXT.md`, où elle est datée.
- Une fonction en cours sur une branche n'est décrite qu'à sa fusion dans
  `main` ; elle est seulement signalée en attendant.
