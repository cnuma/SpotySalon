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

## C — Encodeur

| Code | Action | Attendu | Bloque la fusion de | OK / KO, date |
|---|---|---|---|---|
| C1 | `sudo bash tools/pi/find-encoder-pins.sh 30`, tourner dans les deux sens puis appuyer | Deux GPIO alternent en tournant, un troisième change à l'appui | — | OK 17 déc. 2026 : GPIO23/24 en rotation, GPIO25 à l'appui |
| C2 | Vérifier la broche « + » du module encodeur (s'il en a une) | Reliée au 3,3 V ou absente, jamais au 5 V (P6) ; recommandé tant que le module reste câblé, même inactif (D-06) | — | |

## E — Alimentation

| Code | Action | Attendu | Bloque la fusion de | OK / KO, date |
|---|---|---|---|---|
| E1 | `vcgencmd get_throttled`, `measure_volts core`, `dmesg \| grep -i voltage` au repos | `0x0`, aucun message de sous-tension | — | OK 17 déc. 2026 (`0x0`, 1,2563 V, aucun message) |
| E2 | Même contrôle après plusieurs jours avec de la lecture | `0x0` | — | |

## Résultats

| Date | Version / branche | Partie | Résultat | Suite |
|---|---|---|---|---|
| 17 déc. 2026 | état trouvé | E1 | OK | E2 dans quelques jours (T08) |
| 17 déc. 2026 | `feature/encodeur` `6c4fce6` | C1 | OK : A/B = GPIO23/24, bouton = GPIO25 | C2, puis T06 |
