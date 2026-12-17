# Checkpoint du 17 décembre 2026 — `ab488f9`

Remise en service de l'écran (T03), écran de repos (T12) et outils de
déploiement (T04) fusionnés dans `main` ; version `1.7.0`.

## État

| Rubrique | Valeur |
|---|---|
| Branche | `main`, `ab488f9`, poussée et vérifiée sur le dépôt distant ; ce checkpoint est sur `docs/checkpoint-2026-12-17`, en attente de fusion |
| Autres branches | aucune (`feature/encodeur`, `fix/lcd-remise-en-service`, `fix/lcd-ecran-repos`, `chore/outils` fusionnées puis supprimées) |
| Version | `1.7.0` |
| Déployé sur le Pi | `v1.6.0` / `2f99349` par `tools/deploy.ps1` ; fichiers déployés identiques à `main` (rien n'a changé sous `rootfs/` depuis) ; redéploiement depuis `main` à faire pour afficher `v1.7.0` |
| Matériel | inchangé ; encodeur câblé, inactif (D-06) |
| Hôte du Pi | à redemander au propriétaire |

## Depuis le checkpoint précédent

| Commit | Contenu |
|---|---|
| `1c1cc92` | Fusion de `fix/lcd-remise-en-service` (T03), `1.5.0` ; tests A1 à A10 OK |
| `08d157f`, `2ec812d` | Écran de repos décidé : D-07 remplacée par D-08 (nom seul, écran toujours allumé) |
| `79a5557` | Fusion de `fix/lcd-ecran-repos` (T12), `1.6.0` : hook v1.5, watcher v1.4 ; tests A11 à A16 OK |
| `ab488f9` | Fusion de `chore/outils` (T04), `1.7.0` : `check.ps1`, `deploy.ps1`, splash v1.1 ; tests D1 à D6 OK |

## Mesures

| Mesure | Valeur |
|---|---|
| `get_throttled` | `0x0` au 17 déc. 2026 (E1) ; E2 après quelques jours à faire |
| Charge / mémoire de `lcd-watcher` (G6) | non relevées |

## Suite

- Prochaines étapes : T08 (alimentation, E2), T11 (`/tmp` en RAM ?), T09
  (ménage) de `docs/TODO.md`.
- Tests qui bloquent la prochaine fusion : aucun en attente ; C2 (pas de 5 V
  sur les GPIO de l'encodeur) reste recommandé.
- Nouveaux pièges : ajoutés à `docs/codex/09_PIEGES.md` (sortie passée sur un
  autre appareil, Raspotify redémarré sans événement, accents dans les
  scripts PowerShell 5.1).

Reprise : `docs/START_HERE.md`, branche `main`.
