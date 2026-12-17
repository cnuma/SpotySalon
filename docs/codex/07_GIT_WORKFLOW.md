# 07 — Git et branches

## Branches

- `main` : stable, correspond à ce qui est validé sur le Pi ; aucun
  développement exploratoire direct.
- Branches de travail : `feature/sujet`, `fix/sujet`, `docs/sujet`,
  `chore/sujet`.

## Cycle

```powershell
git checkout main
git pull origin main
git checkout -b feature/sujet
# ... modification, contrôles, déploiement, test sur le Pi ...
git -c core.whitespace=cr-at-eol diff --check
git status
git add <fichiers>
git commit -m "Message impératif précis"
git push -u origin feature/sujet
```

Fusion vers `main` après validation sur le Pi et accord du propriétaire.
Si `git checkout -b` répond que la branche existe déjà, s'arrêter et le
signaler : ne pas poursuivre la séquence sur `main`.

## Commits

Un commit correspond à une intention, ne contient aucun fichier temporaire et
porte un message impératif précis, en français.

## Interdictions

- ne pas versionner `transfert/`, archives, sauvegardes, `*.bak`, journaux
  contenant des adresses, identifiants Spotify ;
- ne pas réécrire une branche publiée sans accord explicite du propriétaire ;
- vérifier un patch dans une copie détachée
  (`git worktree add --detach <dossier> <base>`), jamais sur une branche
  existante.
