# Manifeste du socle SpotySalon

## Origine

- Dépôt source : `cnuma/HATic` (lui-même issu de `cnuma/HAPanel`, issu du
  socle AquaLook)
- Branche : `main`
- Commit : `a6cee73bb0bdf7dcfe9c9dfc0affe5efa6a74b68` (16 décembre 2026)
- Reprise : 17 décembre 2026, décision D-04 (`docs/codex/02_DECISIONS.md`)

## Ce qui est repris

Les règles de **méthode** de HATic, adaptées à un Raspberry Pi sous Linux
(scripts Python et shell, services systemd) au lieu d'un module ESPHome :

| SpotySalon | Source HATic | Traitement |
|---|---|---|
| `CLAUDE.md` | `CLAUDE.md` | adapté |
| `AGENTS.md` | `AGENTS.md` | checklist de démarrage, numérotation (`SPS-R`), impacts d'abord, périmètre minimal, vérification fonctionnelle, hôte du Pi au lieu du port COM, versionnement, cybersécurité, validation des artefacts, déclencheur checkpoint, Git ; mission et priorités réécrites |
| `docs/START_HERE.md` | `docs/START_HERE.md` | adapté |
| `docs/codex/03_INVARIANTS.md` | idem | invariants G repris et transposés au Pi ; invariants propres P1 à P6 nouveaux |
| `docs/codex/04_DEVELOPMENT_RULES.md` | idem | réécrit : Python, shell, systemd, arborescence `rootfs/` |
| `docs/codex/05_BUILD_AND_TEST.md` | idem | réécrit : contrôles syntaxiques sur le PC, déploiement et tests sur le Pi |
| `docs/codex/06_ANTI_REGRESSION.md` | idem | adapté |
| `docs/codex/07_GIT_WORKFLOW.md` | idem | repris |
| `docs/codex/08_RISKS_AND_DEBT.md` | idem | contenu nouveau |
| `docs/codex/09_PIEGES.md` | idem | repris, premiers pièges constatés |
| `docs/codex/10_TASK_HANDOFF.md` | idem | adapté |
| `docs/checkpoints/README.md` | idem | modèle adapté |
| `docs/TODO.md`, `docs/CAHIER_DE_TESTS.md` | idem | format repris (numéros T, codes de test), contenu nouveau |
| `.gitignore`, `.vscode/extensions.json` | idem | adaptés |
| `.gitattributes` | — | nouveau : fins de ligne LF imposées (invariant P5) |

## Volontairement non repris

Règles ESPHome, Home Assistant, LVGL, `tools/build.ps1`, `requirements.txt`,
`secrets.example.yaml` (aucun secret n'est nécessaire au dépôt à ce jour).

## Repris avec un contenu nouveau

`docs/codex/00_CONTEXT.md` et `docs/codex/02_DECISIONS.md` : même rôle que dans
HATic, contenu tiré de l'inventaire du Pi du 17 décembre 2026.

## Report des évolutions

Une règle de méthode améliorée dans un des projets est reportée à la main dans
l'autre, avec mise à jour de ce manifeste.
