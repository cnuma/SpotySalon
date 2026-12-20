# -----------------------------------------------------------------------------
# Projet    : SpotySalon
# Fichier   : tools/deploy.ps1 (lance sur le PC, Windows PowerShell 5.1)
# Version   : v1.4  (2026-12-20)
# Signature : #cNumaProd
# Journal   : v1.0 deploiement des fichiers de l'ecran, /etc/cnuma-release
#                  avec VERSION et SHA, controle sha256 (T04, G5, P1)
#             v1.1 face avant : facade.py et facade.service (T16, D-10)
#             v1.2 page de reglage : reglages.py et ses trois unites (T18, D-19) ;
#                  /etc/spotysalon/reglages.json n'est jamais deploye
#             v1.3 attente de l'heure et chien de garde de Raspotify (T33, D-24) :
#                  raspotify-garde.sh, son service et son timer, complement
#                  raspotify.service.d/attente-heure.conf (l'unite du paquet
#                  n'est pas touchee)
#             v1.4 radios : radio.py et radio.service (T20, D-20) ; /etc/asound.conf
#                  et mpg123 restent installes a la main (05_BUILD_AND_TEST.md)
# Usage     : powershell -ExecutionPolicy Bypass -File tools\deploy.ps1 -Hote <HOTE_PI>
#             ... -Hote <HOTE_PI> -Verifier    # compare le Pi au depot, n'installe rien
#             ... -Simulation                  # prepare le paquet sur le PC seulement
# -----------------------------------------------------------------------------
# Fichier volontairement en ASCII : Windows PowerShell 5.1 lit mal l'UTF-8
# sans BOM. Deux connexions SSH (copie, puis installation avec sudo) : le mot
# de passe peut etre demande deux fois, plus celui de sudo.
# Hors deploiement (coupent le son ou relevent du menage T09) :
# /etc/raspotify/conf, /etc/asound.conf, lcd_daemon.py, lcd-marquee.py,
# lcd-daemon.service : procedure a la main, docs/codex/05_BUILD_AND_TEST.md.

param(
    [string]$Hote = '',
    [string]$Utilisateur = 'cnuma',
    [switch]$Verifier,
    [switch]$Simulation
)

$ErrorActionPreference = 'Stop'
$Racine = Split-Path -Parent $PSScriptRoot
Set-Location $Racine

# Fichiers deployes : chemin sur le Pi (sous rootfs/ dans le depot), mode
$Fichiers = @(
    @{ Chemin = 'usr/local/bin/spotify-event.sh';           Mode = '755' },
    @{ Chemin = 'usr/local/bin/lcd-watcher.py';             Mode = '755' },
    @{ Chemin = 'usr/local/bin/lcd-splash.py';              Mode = '755' },
    @{ Chemin = 'usr/local/bin/facade.py';                  Mode = '755' },
    @{ Chemin = 'etc/systemd/system/lcd-watcher.service';   Mode = '644' },
    @{ Chemin = 'etc/systemd/system/lcd-splash.service';    Mode = '644' },
    @{ Chemin = 'etc/systemd/system/facade.service';        Mode = '644' },
    @{ Chemin = 'usr/local/bin/reglages.py';                Mode = '755' },
    @{ Chemin = 'etc/systemd/system/reglages-web.service';  Mode = '644' },
    @{ Chemin = 'etc/systemd/system/reglages-sauver.service'; Mode = '644' },
    @{ Chemin = 'etc/systemd/system/reglages-sauver.path';  Mode = '644' },
    @{ Chemin = 'usr/local/bin/raspotify-garde.sh';         Mode = '755' },
    @{ Chemin = 'etc/systemd/system/raspotify-garde.service'; Mode = '644' },
    @{ Chemin = 'etc/systemd/system/raspotify-garde.timer'; Mode = '644' },
    @{ Chemin = 'etc/systemd/system/raspotify.service.d/attente-heure.conf'; Mode = '644' },
    @{ Chemin = 'usr/local/bin/radio.py';                   Mode = '755' },
    @{ Chemin = 'etc/systemd/system/radio.service';         Mode = '644' }
)

if (-not $Simulation -and -not $Hote) { throw "Indiquer -Hote <nom ou adresse du Pi> (ou -Simulation)" }

# 1. Controles (G7)
if (-not $Verifier) {
    & powershell -NoProfile -ExecutionPolicy Bypass -File (Join-Path $PSScriptRoot 'check.ps1')
    if ($LASTEXITCODE -ne 0) { throw "Controles KO : rien n'est deploye" }
}

# 2. Identite du deploiement (G5) : VERSION + SHA, +modif si fichiers non commites
$Version = (Get-Content (Join-Path $Racine 'VERSION') -TotalCount 1).Trim()
$Sha = (git rev-parse --short=7 HEAD).Trim()
$Modifs = @(git status --porcelain)
if ($Modifs.Count -gt 0) { $Sha = "$Sha+modif" }
$Date = Get-Date -Format 'yyyy-MM-ddTHH:mm:sszzz'
Write-Host "Deploiement v$Version $Sha"
if ($Modifs.Count -gt 0) { Write-Host "ATTENTION : fichiers non commites, SHA marque +modif" -ForegroundColor Yellow }

# 3. Paquet sur le PC : files/<chemin>, manifest.txt, cnuma-release, install.sh
$Horodatage = Get-Date -Format 'yyyyMMdd-HHmmss'
$NomPaquet = "spotysalon-deploy-$Horodatage"
$Paquet = Join-Path $env:TEMP $NomPaquet
New-Item -ItemType Directory -Path $Paquet | Out-Null
$SansBom = New-Object Text.UTF8Encoding $false
$Manifeste = ''
foreach ($f in $Fichiers) {
    $source = Join-Path $Racine ('rootfs/' + $f.Chemin)
    $cible = Join-Path $Paquet ('files/' + $f.Chemin)
    New-Item -ItemType Directory -Force -Path (Split-Path $cible) | Out-Null
    Copy-Item $source $cible
    $hash = (Get-FileHash -Algorithm SHA256 $source).Hash.ToLower()
    $Manifeste += "$($f.Mode) $($f.Chemin) $hash`n"
}
[IO.File]::WriteAllText((Join-Path $Paquet 'manifest.txt'), $Manifeste, $SansBom)
$Release = "#cNumaProd`nVERSION=v$Version`nSHA=$Sha`nBUILD_DATE=$Date`n"
[IO.File]::WriteAllText((Join-Path $Paquet 'cnuma-release'), $Release, $SansBom)
Copy-Item (Join-Path $PSScriptRoot 'deploy-install.sh') (Join-Path $Paquet 'install.sh')

if ($Simulation) {
    Write-Host "Simulation : paquet pret dans $Paquet (rien n'est envoye)"
    exit 0
}

# 4. Copie sur le Pi, puis installation (ou verification) et menage du paquet
$Dest = "$Utilisateur@$Hote"
& scp -r -q $Paquet "${Dest}:"
if ($LASTEXITCODE -ne 0) { throw "Copie vers $Hote impossible" }
if ($Verifier) {
    $Commande = "bash ~/$NomPaquet/install.sh verify; rc=`$?; rm -rf ~/$NomPaquet; exit `$rc"
    & ssh $Dest $Commande
} else {
    $Commande = "sudo bash ~/$NomPaquet/install.sh install; rc=`$?; rm -rf ~/$NomPaquet; exit `$rc"
    & ssh -t $Dest $Commande
}
$Code = $LASTEXITCODE
Remove-Item -Recurse -Force $Paquet
if ($Code -ne 0) { Write-Host "RESULTAT SUR LE PI : KO (code $Code)" -ForegroundColor Red; exit 1 }
Write-Host "RESULTAT SUR LE PI : OK" -ForegroundColor Green
exit 0
