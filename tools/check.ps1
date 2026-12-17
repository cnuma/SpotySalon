# -----------------------------------------------------------------------------
# Projet    : SpotySalon
# Fichier   : tools/check.ps1 (lance sur le PC, Windows PowerShell 5.1)
# Version   : v1.0  (2026-12-17)
# Signature : #cNumaProd
# Journal   : v1.0 controles G7 / P5 avant livraison (T04)
# Usage     : powershell -ExecutionPolicy Bypass -File tools\check.ps1
# Sortie    : code 0 si tout est OK, 1 sinon
# -----------------------------------------------------------------------------
# Fichier volontairement en ASCII : Windows PowerShell 5.1 lit mal l'UTF-8
# sans BOM.

$ErrorActionPreference = 'Stop'
$Racine = Split-Path -Parent $PSScriptRoot
Set-Location $Racine
$script:ko = 0

function Write-Resultat([string]$Nom, [bool]$Ok) {
    if ($Ok) { Write-Host "  OK  $Nom" } else { Write-Host "  KO  $Nom" -ForegroundColor Red; $script:ko++ }
}

# bash de Git for Windows (pas celui de WSL)
$Git = (Get-Command git).Source
$Bash = Join-Path (Split-Path (Split-Path $Git)) 'bin\bash.exe'
if (-not (Test-Path $Bash)) { $Bash = (Get-Command bash).Source }
$Python = (Get-Command python).Source

# fichiers suivis et nouveaux fichiers non ignores
$Suivis = @(git ls-files --cached --others --exclude-standard rootfs tools)

Write-Host "1. Espaces et fins de ligne du diff (git diff --check)"
git -c core.whitespace=cr-at-eol diff --check
Write-Resultat 'git diff --check' ($LASTEXITCODE -eq 0)

Write-Host "2. Aucun CR dans les fichiers destines au Pi (P5)"
$avecCR = @($Suivis | Where-Object { $_ -notlike '*.ps1' } |
    Where-Object { [IO.File]::ReadAllBytes((Join-Path $Racine $_)) -contains 13 })
foreach ($f in $avecCR) { Write-Host "      CR dans $f" }
Write-Resultat 'fichiers rootfs/ et tools/ sans CR' ($avecCR.Count -eq 0)

Write-Host "3. Shell : bash -n"
foreach ($f in $Suivis | Where-Object { $_ -like '*.sh' }) {
    & $Bash -n $f
    Write-Resultat "bash -n $f" ($LASTEXITCODE -eq 0)
}

Write-Host "4. Python : compilation (sans ecrire de __pycache__)"
foreach ($f in $Suivis | Where-Object { $_ -like '*.py' }) {
    & $Python -c "import sys; compile(open(sys.argv[1], encoding='utf-8').read(), sys.argv[1], 'exec')" $f
    Write-Resultat "compile $f" ($LASTEXITCODE -eq 0)
}

Write-Host "5. PowerShell : analyse syntaxique"
foreach ($f in $Suivis | Where-Object { $_ -like '*.ps1' }) {
    $erreurs = $null
    [void][Management.Automation.Language.Parser]::ParseFile((Join-Path $Racine $f), [ref]$null, [ref]$erreurs)
    Write-Resultat "analyse $f" ($erreurs.Count -eq 0)
}

if ($script:ko -eq 0) { Write-Host "CONTROLES : OK" -ForegroundColor Green; exit 0 }
Write-Host "CONTROLES : $($script:ko) KO" -ForegroundColor Red
exit 1
