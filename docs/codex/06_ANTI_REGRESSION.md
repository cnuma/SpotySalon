# 06 — Protocole anti-régression

## Principe

La dernière version de `main` ou le dernier checkpoint explicitement validé
est la seule base autorisée, comparée à ce qui est réellement installé sur le
Pi (P1).

## Avant modification

Documenter branche, commit, checkpoint, fichiers et services concernés,
décisions D-xx et invariants touchés, comportement actuel et attendu.

## Pendant la modification

- petites étapes, aucun changement opportuniste ;
- pas de reformatage global, pas de duplication ;
- sauvegarde sur le Pi de chaque fichier remplacé (`<fichier>.vX.Y`) ;
- contrôle fréquent du diff.

## Contrôle des fichiers

- pas de GPIO ni d'adresse I2C revendiqués par deux services (G2, P4) ;
- hook toujours en `exit 0`, sans attente (G1, P2) ;
- `umask 022` conservé dans le hook (P3) ;
- pas de secret ni d'adresse (G9) ;
- pas de renommage de service, de fichier installé ou du nom Spotify Connect
  (G8, G10) ;
- fins de ligne LF (P5).

## Après modification

```powershell
git -c core.whitespace=cr-at-eol diff --check
```

Puis les contrôles de `05_BUILD_AND_TEST.md`.

## Revue du diff

1. Chaque ligne modifiée est-elle nécessaire ?
2. Un nom de service, de fichier ou le nom Spotify Connect a-t-il changé ?
3. Le hook peut-il bloquer librespot ou sortir en erreur ?
4. Une écriture fréquente sur la carte SD a-t-elle été ajoutée ?
5. Le temps restant peut-il reculer ou être faux après un événement ?
6. La documentation (`00_CONTEXT.md`, `02_DECISIONS.md`, registre des risques)
   doit-elle être mise à jour ?

## Conditions d'arrêt

Revenir à la base si : patch corrompu, transformation ambiguë, ancre non
trouvée, occurrences inattendues, fichier du Pi différent de celui du dépôt
sans explication, fichier entier remplacé sans justification.

## Livraison

Le bilan indique base utilisée, fichiers modifiés et non modifiés, contrôles,
tests réalisés et restants, risques résiduels, commit et checkpoint.
