# Cahier de tests — SpotySalon

Tous les tests lancés et pas encore confirmés, en un seul endroit (G13). Chaque
ligne se coche **OK** ou **KO** avec sa date ; en cas de KO, noter ce qui a été
vu (et l'heure, pour retrouver les journaux).

- **Ordre :** d'abord les tests qui bloquent une fusion ; les autres quand
  l'occasion se présente.
- **Codes (G13) :** une lettre par fonction, puis un numéro. Un code n'est jamais
  réattribué : un test retiré est barré, un test ajouté prend le numéro suivant.
- **Colonne « Bloque la fusion de » :** la branche que ce test doit valider avant
  sa fusion dans `main` ; « (fusionnée) » une fois fusionnée ; « — » sinon.
- **Rapport :** donner les codes KO (par exemple « A3 KO : … ») ; les tests non
  faits restent vides.

## E — Alimentation

| Code | Action | Attendu | Bloque la fusion de | OK / KO, date |
|---|---|---|---|---|
| E1 | `vcgencmd get_throttled`, `measure_volts core`, `dmesg \| grep -i voltage` au repos | `0x0`, aucun message de sous-tension | — | OK 17 déc. 2026 (`0x0`, 1,2563 V, aucun message) |
| E2 | Même contrôle après plusieurs jours avec de la lecture | `0x0` | — | |

## Résultats

| Date | Version / branche | Partie | Résultat | Suite |
|---|---|---|---|---|
| 17 déc. 2026 | état trouvé | E1 | OK | E2 dans quelques jours (T08) |
