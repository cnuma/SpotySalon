# 03 — Invariants

Un invariant ne se modifie que sur demande explicite du propriétaire, avec une
décision dans `02_DECISIONS.md`, des tests et un checkpoint.

## Invariants de méthode (repris de HATic, transposés au Pi)

| ID | Règle |
|---|---|
| G1 | **Non-blocage :** aucun script appelé par librespot n'attend ni ne fait de traitement long ; les boucles des services dorment entre deux passes (pas d'attente active). |
| G2 | **Propriétaire unique :** une broche GPIO, une adresse I2C ou un périphérique n'a qu'un seul service propriétaire, inscrit dans `00_CONTEXT.md` § 2. L'écran (`0x27`) appartient à `lcd-watcher` (le splash s'efface avant lui). |
| G3 | **Persistance sobre :** aucune écriture fréquente sur la carte SD ; l'état vivant est en RAM (`/run`). |
| G5 | **Source unique de version :** version et SHA viennent de `VERSION` et de Git, écrits sur le Pi au déploiement (`/etc/cnuma-release`) ; jamais à la main. |
| G6 | **Sobriété du Pi :** charge processeur et mémoire des services ajoutés relevées à chaque palier et consignées au checkpoint ; `vcgencmd get_throttled` à `0x0`. |
| G7 | **Artefacts vérifiés :** tout script, unité ou patch livré est validé avec l'outil prévu (`bash -n`, `py_compile`, `systemd-analyze verify`, `git apply --check`). |
| G8 | **Noms de fichiers :** un fichier modifié ou livré conserve exactement son nom et son chemin d'installation, sans suffixe ni renommage non demandé. |
| G9 | **Aucun secret dans le dépôt :** identifiants Spotify, jetons, mots de passe, clés SSH, adresses IP et noms de réseau Wi-Fi restent hors du dépôt (fichiers, checkpoints, messages de commit) ; la documentation écrit `<HOTE_PI>`. |
| G10 | **Identifiants stables :** nom Spotify Connect (`SpotiPi - Salon`), nom d'hôte, noms des services systemd ; un renommage exige une décision (le téléphone et les habitudes de la maison s'y lient). |
| G11 | **Procédure d'installation versionnée :** toute installation ou tout réglage sur le Pi est écrit dans le dépôt dans le même commit, y compris une explication donnée dans la conversation. |
| G12 | **Moment de la mise à jour documentaire :** la documentation est mise à jour dans le même commit que la modification ; le statut (`TODO.md` « fait », `VERSION`, checkpoint) seulement après validation par le propriétaire, à la fusion dans `main`. |
| G13 | **Cahier de tests tenu à jour :** chaque test a un code stable (lettre de fonction + numéro), jamais réattribué ; un test retiré est barré. Chaque ligne donne l'action, l'attendu, la branche dont elle bloque la fusion et une case OK / KO datée. Les retours du propriétaire sont reportés dès réception. |
| G14 | **Suivi de chat en chat par le dépôt :** toute information réutilisable est d'abord écrite dans son fichier de référence (`docs/START_HERE.md`, tableau « Où écrire quoi ») ; le checkpoint de reprise ne contient que l'état variable et y renvoie. |

## Invariants propres au boîtier

| ID | Règle | Origine |
|---|---|---|
| P1 | Le dépôt (`rootfs/`) est la référence des fichiers du Pi : rien n'est modifié à la main sur le Pi sans être reporté dans le dépôt, et l'écart éventuel est signalé. | D-05 |
| P2 | La musique passe avant tout : le hook rend la main vite et sort toujours en `exit 0` ; un écran ou un encodeur en panne ne touche pas à `raspotify.service`. | AGENTS.md, mission |
| P3 | Les fichiers de `/run/librespot` sont lisibles par l'utilisateur de l'écran (`cnuma`) : le hook force `umask 022` (Raspotify impose `077`). | `09_PIEGES.md` |
| P4 | Seul `lcd-watcher` écrit sur l'écran en fonctionnement ; aucun autre service d'affichage actif en parallèle. | D-03, G2 |
| P5 | Tout fichier déployé sur le Pi a des fins de ligne LF (`.gitattributes`). | — |
| P6 | Aucune broche GPIO ne reçoit plus de 3,3 V. Si le module encodeur a une broche « + » (type KY-040, résistances de tirage intégrées), elle est alimentée en 3,3 V, jamais en 5 V. | sécurité électrique |
