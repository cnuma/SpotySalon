# Checkpoints

Un checkpoint est un document de reprise, nommé
`CHECKPOINT_YYYY-MM-DD_<sha-court>.md`, créé selon le déclencheur « checkpoint »
de `AGENTS.md`. Il ne donne que l'état du jour.

Créer un checkpoint après : fusion d'une fonctionnalité, modification
matérielle, résultat de recette, correction critique, mise à jour significative
des règles, ou avant de changer de chat.

## Règles de rédaction (G14)

- **Court et variable seulement :** toute information réutilisable est d'abord
  écrite dans son fichier de référence (`docs/START_HERE.md`, « Où écrire
  quoi »), puis citée.
- **Jamais :** adresse IP, mot de passe, clé, nom de réseau Wi-Fi, identifiant
  Spotify (G9). Le checkpoint écrit « à redemander au propriétaire ».
- **Le reste à faire** n'est pas recopié : le checkpoint cite les trois
  premiers sujets du TODO, par leur numéro (`T…`), et les tests qui bloquent
  la prochaine fusion.

## Modèle

```markdown
# Checkpoint du <date> — `<sha>`

<Une phrase : ce qui a changé depuis le checkpoint précédent.>

## État

| Rubrique | Valeur |
|---|---|
| Branche | `<branche>`, `<sha>`, poussée et vérifiée sur le dépôt distant |
| Version | `<VERSION>` |
| Déployé sur le Pi | `<VERSION>` / `<sha>` (lu dans `/etc/cnuma-release`) ; écarts Pi/dépôt connus |
| Matériel | montage, câblage modifié |

## Depuis le checkpoint précédent

| Commit | Contenu |
|---|---|

## Mesures

| Mesure | Valeur |
|---|---|
| `get_throttled` | |
| Charge / mémoire des services ajoutés (G6) | |

## Suite

- Prochaine étape : T<nn> de `docs/TODO.md` : <sujet>.
- Tests qui bloquent la prochaine fusion : <codes> (`docs/CAHIER_DE_TESTS.md`).
- Nouveaux pièges : ajoutés à `docs/codex/09_PIEGES.md` (ou « aucun »).

Reprise : `docs/START_HERE.md`, branche `<branche>`.
```
