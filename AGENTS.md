# AGENTS.md — SpotySalon

## Mission

Ce dépôt contient les scripts, les services systemd, la configuration et la
documentation de SpotySalon : un Raspberry Pi 3B qui reçoit Spotify Connect
(Raspotify / librespot) et l'envoie par un DAC USB vers l'ampli du salon,
avec un écran LCD 16×2 et un encodeur rotatif.

Toute intervention automatisée ou assistée (Claude Code, Codex) doit préserver
en priorité :

1. la lecture audio : rien de ce que le dépôt ajoute (écran, encodeur, hook)
   ne doit couper, retarder ou dégrader le son (invariant P2) ;
2. les décisions de `docs/codex/02_DECISIONS.md` ;
3. la stabilité des identifiants visibles : nom Spotify Connect, nom d'hôte,
   noms des services (G10) ;
4. la sécurité électrique : alimentation 5 V dimensionnée, aucune broche GPIO
   reliée à plus de 3,3 V ;
5. les invariants de `docs/codex/03_INVARIANTS.md`.

Aucun choix matériel ou logiciel n'est fait sur une hypothèse : poser la
question au propriétaire.

## Source de vérité

- Dépôt : `cnuma/SpotySalon`
- Branche stable : `main`
- Point d'entrée de reprise : `docs/START_HERE.md`, puis le checkpoint le plus
  récent de `docs/checkpoints/`
- Origine des règles de méthode : HAPanel par HATic, voir `SOCLE_MANIFEST.md`

Les fichiers installés sur le Pi vivent dans le dépôt sous `rootfs/`, à leur
chemin réel (`rootfs/usr/local/bin/…` → `/usr/local/bin/…`). Ils ne sont
jamais modifiés à la main sur le Pi sans être reportés dans le dépôt (P1).

Ne jamais reconstruire un fichier depuis un ancien extrait, un souvenir, une
conversation ou une version locale non vérifiée si le dépôt ou le Pi contient
une version plus récente : la récupérer. Une décision n'est acquise que
lorsqu'elle est inscrite dans le dépôt.

## Lecture obligatoire avant modification

1. `AGENTS.md`
2. `docs/codex/00_CONTEXT.md`
3. `docs/codex/03_INVARIANTS.md`
4. `docs/codex/04_DEVELOPMENT_RULES.md`
5. `docs/codex/05_BUILD_AND_TEST.md`
6. le ou les fichiers réellement concernés

Pour une évolution significative, lire aussi `docs/codex/02_DECISIONS.md`,
`docs/codex/06_ANTI_REGRESSION.md` et `docs/codex/10_TASK_HANDOFF.md`.

### Checklist automatique au début de chaque chat SpotySalon

L'utilisateur ne doit pas avoir à demander cette passe. Avant toute analyse,
proposition, commande Git, déploiement ou test sur le Pi :

1. commencer la numérotation conversationnelle à `SPS-R001` ;
2. identifier le dépôt, la branche ou le checkpoint de reprise demandé ;
3. lire la version courante de `AGENTS.md` depuis Git ;
4. exécuter l'ordre de lecture obligatoire ;
5. vérifier le dernier checkpoint applicable ;
6. relire les fichiers concernés sous `rootfs/` avant de proposer une
   commande ;
7. demander l'hôte du Pi (nom ou adresse) avant toute commande qui en
   dépend ;
8. regrouper les commandes Git, contrôles, déploiement et journaux dans un
   seul bloc continu, dans l'ordre exact d'exécution ;
9. signaler toute divergence entre branche de travail, `main`, checkpoint,
   règles documentaires et fichiers réellement présents sur le Pi ;
10. ne commencer aucune modification tant que cette passe n'est pas terminée.

## Règles impératives

### Numérotation des réponses de l'agent

- Toute réponse principale commence par `SPS-RNNN` (`SPS-R001`,
  `SPS-R002`…), remis à `SPS-R001` à chaque nouveau chat ; les messages
  intermédiaires d'une même réponse prennent un suffixe (`SPS-R004.1`).
- Au-delà d'environ `SPS-R030`, signaler que le chat devient profond et
  proposer un checkpoint avant de poursuivre.

### Choix soumis au propriétaire : impacts d'abord

Avant de demander une décision (choix entre options, action irréversible ou
visible de l'extérieur, écart à une règle du dépôt) :

- expliquer en mots simples ce qui est proposé, sans jargon non défini ;
- pour chaque option : l'action exacte, ce qu'elle change et ne change pas,
  ce que le propriétaire aura à faire ensuite, le risque et ce qui est
  irréversible ;
- donner une recommandation argumentée et dire quelles informations
  pourraient la changer ;
- ne jamais lancer l'action avant l'accord explicite donné après cette
  explication.

### Périmètre minimal

- Modifier le minimum nécessaire ; ne pas réécrire un fichier complet pour
  une modification locale ; pas de reformatage global.
- Ne jamais renommer le nom Spotify Connect, le nom d'hôte, un service
  systemd ou un fichier installé sur le Pi sans décision documentée (G8, G10).
- Ne pas supprimer un comportement existant sous prétexte de simplification.

### Vérification fonctionnelle obligatoire

- Une modification n'est validée ni par sa présence dans le dépôt, ni par un
  contrôle syntaxique.
- Vérifier toute la chaîne : événement librespot reçu par le hook, état écrit
  dans `/run/librespot`, lu par le service, affiché sur l'écran ; pour
  l'encodeur : action physique, effet sur la lecture, retour sur l'écran et
  sur le téléphone.
- Vérifier les cas : redémarrage du Pi, redémarrage de Raspotify, téléphone
  déconnecté puis reconnecté, pause, changement de morceau, avance rapide.
- Si la vérification sur le Pi n'a pas été faite, le dire explicitement.

### Hôte du Pi

Avant le premier déploiement ou la première lecture de journaux d'une session,
demander l'hôte du Pi (nom mDNS ou adresse IP). Ne jamais reprendre celui
d'une ancienne session. Tant qu'il n'est pas confirmé, utiliser `<HOTE_PI>`.
Les commandes sur le Pi sont lancées par le propriétaire (copier-coller), sauf
décision contraire.

### Versionnement et identité de déploiement

- Version fonctionnelle `MAJEUR.MINEUR.CORRECTIF` (suffixe `-dev`, `-beta`,
  `-rc`), dans le fichier unique `VERSION`.
- La version et le SHA Git sont écrits sur le Pi au déploiement, dans
  `/etc/cnuma-release` (lu par l'écran de démarrage), jamais à la main ; un
  SHA suffixé `+modif` signale des fichiers non commités.
- L'en-tête de chaque script garde son propre numéro de version et son
  journal des modifications.
- Proposer une évolution de version à chaque palier ou correction publiée.

### Cybersécurité

- Le dépôt est public : aucun secret dans Git, un journal ou un chat.
  Identifiants Spotify, mots de passe, clés SSH et adresses restent hors du
  dépôt (G9).
- Toute nouvelle surface (port réseau ouvert, jeton d'API Spotify, accès
  distant) est inscrite dans `docs/codex/08_RISKS_AND_DEBT.md` avant fusion.

### Validation obligatoire des fichiers livrés

- Tout script shell passe `bash -n`, tout script Python `py_compile`, tout
  fichier livré est contrôlé sans CR ; sur le Pi, toute unité passe
  `systemd-analyze verify` ; tout patch passe `git apply --check`, une
  application réelle dans une copie, puis `git diff --check`.
- Ne jamais utiliser l'utilisateur comme premier testeur d'un artefact que
  l'agent pouvait vérifier (simulation sur le PC quand c'est possible). Si la
  validation est impossible, le dire avant livraison et fournir la commande de
  contrôle sur le Pi.

## Déclencheur permanent : checkpoint

Lorsque l'utilisateur écrit exactement « checkpoint » :

1. identifier branche, commit et état Git ;
2. vérifier que les contrôles passent et que le dépôt est propre ;
3. reporter d'abord dans son fichier de référence toute information
   réutilisable apprise depuis le dernier checkpoint (pièges : `09_PIEGES.md` ;
   reste à faire et priorités : `docs/TODO.md` ; tests : cahier ; matériel,
   mesures, brochage : `00_CONTEXT.md` ; décisions : `02_DECISIONS.md`) ;
4. créer `docs/checkpoints/CHECKPOINT_YYYY-MM-DD_<sha-court>.md` selon le
   modèle de `docs/checkpoints/README.md` : état variable seulement ; aucune
   adresse IP ni mot de passe (G9, G14) ;
5. ajouter, committer et pousser ce document, puis vérifier qu'il est bien
   sur le dépôt distant avant de l'annoncer ;
6. fournir un bloc minimal de reprise prêt à copier dans un nouveau chat
   (branche et nom du checkpoint ; `docs/START_HERE.md` fait le reste).

## Procédure obligatoire avant livraison

1. Identifier la branche et le commit de base.
2. Lister les fichiers de `rootfs/` et les services concernés.
3. Énoncer les invariants et décisions à préserver.
4. Faire la modification minimale.
5. Contrôles syntaxiques sur le PC (`05_BUILD_AND_TEST.md`) et simulation
   quand c'est possible.
6. Demander l'hôte du Pi avant tout déploiement.
7. Déployer, lire les journaux (`journalctl`), tester les cas de la
   vérification fonctionnelle.
8. `git -c core.whitespace=cr-at-eol diff --check` et relecture du diff :
   duplication, hors périmètre, identifiant renommé.
9. Documenter : fichiers modifiés et volontairement non modifiés, contrôles,
   tests réalisés et restant à faire, risques.
10. Ajouter au cahier de tests (`docs/CAHIER_DE_TESTS.md`) les tests de la
    fonction, dans le même commit ; y reporter chaque retour du propriétaire
    dès réception (G13).

## Git

- `main` est stable ; toute évolution passe par `feature/…`, `fix/…`,
  `docs/…` ou `chore/…`.
- Si `git checkout -b` répond qu'une branche existe déjà, s'arrêter et
  signaler : ne jamais poursuivre la séquence sur `main`.
- Commits petits, explicites, testables ; pas de script cassé poussé.
- Pousser une branche de travail ne demande pas d'accord : la signaler dans
  la réponse. Fusionner ou pousser sur `main` reste soumis à l'accord du
  propriétaire.
- Documentation dans le même commit que la modification ; statut (`TODO.md`
  « fait », `VERSION`, checkpoint) seulement après validation par le
  propriétaire, à la fusion dans `main` (G12).
- Ne jamais réécrire une branche publiée sans accord explicite du
  propriétaire ; si accordé, `git push --force-with-lease=<branche>:<sha>`.
- Supprimer une branche de travail seulement avec l'accord du propriétaire et
  une fois fusionnée dans `main`. Jamais `main`.

## Style de travail

- Expliquer hypothèses et limites ; préserver les décisions validées.
- Ne jamais présenter une valeur calculée ou supposée comme mesurée : la
  mesure s'inscrit dans `00_CONTEXT.md` avec sa date.
- Ne jamais masquer une régression sous une simplification.
- Toute procédure d'installation ou de réglage sur le Pi est écrite dans le
  dépôt, y compris celle donnée dans la conversation (G11).
