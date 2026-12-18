# SpotySalon — START HERE

Point d'entrée officiel de la documentation.

## Ordre de lecture

1. `AGENTS.md` — règles impératives et checklist de démarrage ;
2. le checkpoint le plus récent de `docs/checkpoints/` — état du jour, court ;
3. `docs/TODO.md` — reste à faire, **par ordre de priorité** ;
4. `docs/CAHIER_DE_TESTS.md` — recette, tests restants et ce qui bloque chaque
   fusion ;
5. `docs/codex/09_PIEGES.md` — pièges connus ;
6. `docs/codex/00_CONTEXT.md` — matériel, logiciels, chaîne d'affichage,
   fichiers sur le Pi ;
7. `docs/codex/03_INVARIANTS.md`, `04_DEVELOPMENT_RULES.md`,
   `05_BUILD_AND_TEST.md` ;
8. `docs/codex/02_DECISIONS.md`, `06_ANTI_REGRESSION.md`,
   `08_RISKS_AND_DEBT.md`, `10_TASK_HANDOFF.md` pour une évolution
   significative ;
9. `docs/technique/` — référentiel technique : le boîtier tel qu'il est sur
   `main`, pour le comprendre ou le faire évoluer (T25, en rédaction).

## Où écrire quoi (G14)

| Information | Fichier de référence |
|---|---|
| Reste à faire et ordre des développements | `docs/TODO.md` |
| Recette, tests restants, fusions bloquées | `docs/CAHIER_DE_TESTS.md` |
| Pièges | `docs/codex/09_PIEGES.md` |
| Matériel, brochage GPIO, logiciels, fichiers sur le Pi, mesures | `docs/codex/00_CONTEXT.md` |
| Décisions | `docs/codex/02_DECISIONS.md` |
| Description de l'état courant (architecture, composants, fonctionnement) | `docs/technique/` ; mise à jour avec chaque évolution |
| Invariants | `docs/codex/03_INVARIANTS.md` |
| Contrôles, déploiement, tests sur le Pi | `docs/codex/05_BUILD_AND_TEST.md` |
| Risques, surfaces exposées, dette | `docs/codex/08_RISKS_AND_DEBT.md` |
| État du jour (branche, commit, version déployée) | `docs/checkpoints/CHECKPOINT_YYYY-MM-DD_<sha>.md` |

## Reprise d'un chat

Le checkpoint donne la branche ; le reste ne change pas d'un chat à l'autre (G14).

```powershell
cd <dossier du dépôt cloné>
git fetch origin
git checkout <branche du checkpoint>
git pull origin <branche du checkpoint>
git status
```

Puis demander au propriétaire l'hôte du Pi avant toute commande qui le vise :
il n'est jamais écrit dans le dépôt (G9).

## Source de vérité

Le dépôt `cnuma/SpotySalon` est la mémoire officielle du projet. En cas de
contradiction, l'ordre de confiance est :

1. fichiers de `rootfs/` du commit ciblé, comparés à ce qui est réellement
   installé sur le Pi ;
2. checkpoint exact ;
3. invariants et décisions ;
4. documentation `docs/codex/` ;
5. TODO, cahier de tests et notes ;
6. conversations.

Une contradiction détectée se corrige dans le dépôt, pas oralement.

## Principes documentaires

- faire évoluer le document de référence existant plutôt que créer un doublon ;
- conserver l'historique et la justification des décisions ;
- ne jamais présenter une hypothèse, une valeur calculée ou une fonction prévue
  comme un fait mesuré ou un comportement implémenté ;
- mettre à jour la documentation dans le même lot que les fichiers ;
- une information utile d'un chat à l'autre s'écrit d'abord dans son fichier de
  référence ; le checkpoint y renvoie (G14).
