# Programme d'origine du Nano (état trouvé, T16)

`nano-origine.hex` est l'image complète de la flash du Nano trouvé sur la
carte d'interface : clone CH340, **ATmega168**, lue le 18 déc. 2026 avec
`avrdude` (`05_BUILD_AND_TEST.md`). Le code source n'a pas été retrouvé.

- SHA-256 : `e94d58d4a2f1acab7faa7e6a4d7a1aca544823ef61951ddabec9d80b37c83317`
- `0x0000`–`0x0D70` : programme en service (textes `BP Pwr appuy…`,
  `pwrRpi:`) : au démarrage, seul le Nano est alimenté, la LED du bouton
  marche/arrêt respire, un appui met le Pi sous tension (D2 → Q7 → IRF4905).
- `0x0D80`–`0x1B80` : restes d'un ancien programme de suiveur solaire, non
  effacés par le téléversement suivant, inutilisés.
- `0x3800`–`0x3FB0` : chargeur d'origine (19200 bauds).

Le Nano 168 a été retiré de la carte par le propriétaire le 18 déc. 2026 et
conservé, programme d'origine intact : le retour arrière le plus simple est
de le remettre en place. Pour reprogrammer un ATmega168 avec cette image :

```powershell
# sur le PC, depuis la racine du dépôt (COMn : port du Nano)
$avr = Get-ChildItem "$env:LOCALAPPDATA\Arduino15\packages\arduino\tools\avrdude" -Directory | Select-Object -Last 1
& "$($avr.FullName)\bin\avrdude.exe" -C "$($avr.FullName)\etc\avrdude.conf" -p atmega168 -c arduino -P COMn -b 19200 -U flash:w:nano\origine\nano-origine.hex:i
```

L'image ne convient pas à un ATmega328P (autre puce, autre chargeur).
