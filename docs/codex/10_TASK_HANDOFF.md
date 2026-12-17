# 10 — Transmission de tâches à un agent

La référence est toujours `main` et le checkpoint le plus récent de
`docs/checkpoints/`. Un résumé de chat ne remplace jamais les fichiers du
dépôt.

## Format de mission

```text
Titre :
Branche de base :
Commit de base :
Checkpoint applicable :
Documents obligatoires lus :
Objectif :
Hors périmètre :
Fichiers pressentis (rootfs/…) :
Services touchés :
Décisions D-xx et invariants :
Critères d'acceptation :
Contrôles sur le PC :
Tests sur le Pi :
Livrables :
```

## Réponse attendue avant code

1. compréhension de l'objectif ;
2. base, branche, commit et checkpoint ;
3. confirmation des fichiers de gouvernance lus ;
4. fichiers et services concernés ;
5. risques, décisions et invariants ;
6. plan de modification et plan de test ;
7. confirmation que l'hôte du Pi sera redemandé avant déploiement.

## Réponse attendue après code

```text
Base utilisée :
Fichiers modifiés :
Services modifiés :
Fichiers non modifiés :
Diff hors périmètre :
Contrôles (bash -n, py_compile, systemd-analyze verify) :
Tests sur le Pi (redémarrages, pause, changement de morceau, avance) :
Hôte du Pi confirmé :
Charge processeur / mémoire, get_throttled :
Résultat observé :
Risques résiduels :
Commit proposé :
Checkpoint proposé :
```

## Définition de terminé

Les critères sont couverts, les tests requis sont exécutés ou explicitement
laissés à faire, le diff est limité, la documentation est à jour, le dépôt
est propre, le Pi correspond au dépôt et un checkpoint est créé si l'état de
reprise change.
