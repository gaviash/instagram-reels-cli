<#
Installation reproductible de `reels` sous Windows (PowerShell 5.1 ou 7), équivalent de install.sh.
Rien n'est écrit hors de ce dossier, sauf avec -Link (lanceur ~\.local\bin\reels.ps1, jamais écrasé).
Accès réseau : GitHub (upstream) et PyPI (dépendances). Aucune requête Instagram sans -Online.

  powershell -ExecutionPolicy Bypass -File .\install.ps1            installe et vérifie (hors ligne)
  powershell -ExecutionPolicy Bypass -File .\install.ps1 -Online    + une vraie recherche (1 requête)
  powershell -ExecutionPolicy Bypass -File .\install.ps1 -Link      + lanceur dans ~\.local\bin
#>
param([switch]$Online, [switch]$Link)
# "Continue" : sous PowerShell 5.1, "Stop" rendrait fatale toute ligne écrite sur stderr par git ou python.
# Chaque programme est contrôlé par son code de sortie ($LASTEXITCODE), chaque cmdlet par -ErrorAction Stop.
$ErrorActionPreference = "Continue"
Set-Location -LiteralPath $PSScriptRoot -ErrorAction Stop

function Step($text) { Write-Host ""; Write-Host "== $text" }
function Die($text) { [Console]::Error.WriteLine("ERREUR : $text"); exit 1 }
function Has($name) { [bool](Get-Command $name -ErrorAction SilentlyContinue) }
function Run {
    # Lance un programme ; s'arrête si son code de sortie n'est pas 0.
    $exe = $args[0]; $rest = @($args | Select-Object -Skip 1)
    & $exe @rest
    if ($LASTEXITCODE -ne 0) { Die "$exe a échoué (code $LASTEXITCODE)" }
}

$UpstreamUrl = "https://github.com/omkarcloud/instagram-scraper.git"
$Commit = (Get-Content -Raw -LiteralPath "UPSTREAM_COMMIT" -ErrorAction Stop).Trim()
if ($Commit -notmatch '^[0-9a-f]{40}$') { Die "UPSTREAM_COMMIT doit contenir un SHA complet (40 caractères hexadécimaux)" }
$OnWindows = ($PSVersionTable.PSVersion.Major -lt 6) -or $IsWindows
if ($OnWindows) { $VenvPy = Join-Path $PSScriptRoot ".venv\Scripts\python.exe" } else { $VenvPy = Join-Path $PSScriptRoot ".venv/bin/python" }

Step "1/5 Prérequis"
if (-not (Has git)) { Die "git est requis (winget install Git.Git)" }
$Py = $null
foreach ($cand in @("py", "python", "python3")) {   # « python » peut être l'alias du Microsoft Store : on le teste
    if (-not (Has $cand)) { continue }
    $pre = @(); if ($cand -eq "py") { $pre = @("-3") }
    & $cand @pre -c "import sys; sys.exit(sys.version_info < (3, 10))" 2>$null
    if ($LASTEXITCODE -eq 0) {
        $Py = (& $cand @pre -c "import sys; print(sys.executable)").Trim()
        break
    }
}
if ($Py) { Write-Host "python : $(& $Py --version) ($Py)" }
elseif (Has uv) { Write-Host "python : aucun >= 3.10 trouvé, uv en installera un (3.12)" }
else { Die "python >= 3.10 requis (winget install Python.Python.3.12) ou uv (winget install astral-sh.uv)" }
if (Has yt-dlp) { Write-Host "yt-dlp : $(yt-dlp --version)" }
else { Write-Host "yt-dlp : ABSENT (meta, --enrich ytdlp et download indisponibles ; winget install yt-dlp.yt-dlp)" }
if (Has ffmpeg) { Write-Host "ffmpeg : présent" }
else { Write-Host "ffmpeg : ABSENT (yt-dlp ne pourra pas fusionner vidéo + audio ; winget install Gyan.FFmpeg)" }

Step "2/5 Code upstream épinglé ($Commit)"
if (-not (Test-Path -LiteralPath "upstream\.git")) { Run git clone --quiet $UpstreamUrl upstream }
$status = git -C upstream status --porcelain
if ($LASTEXITCODE -ne 0) { Die "git status a échoué dans upstream\" }
if ($status) { Die "upstream\ contient des modifications locales : les annuler ou supprimer le dossier" }
git -C upstream cat-file -e "$Commit^{commit}" 2>$null
if ($LASTEXITCODE -ne 0) { Run git -C upstream fetch --quiet origin }
Run git -C upstream -c advice.detachedHead=false checkout --quiet $Commit
if ((git -C upstream rev-parse HEAD).Trim() -ne $Commit) { Die "commit upstream inattendu" }
Write-Host "upstream : $(git -C upstream log -1 --format='%h %ad %s' --date=short)"

Step "3/5 Environnement virtuel .venv (dépendances vérifiées par hachage)"
if (Has uv) {
    if (-not (Test-Path -LiteralPath $VenvPy)) {
        if ($Py) { Run uv venv --quiet --python $Py .venv } else { Run uv venv --quiet --python 3.12 .venv }
    }
    Run uv pip sync --quiet --python $VenvPy --require-hashes requirements.lock
} elseif ($Py) {
    if (-not (Test-Path -LiteralPath $VenvPy)) { Run $Py -m venv .venv }
    & $VenvPy -m pip --version *> $null
    if ($LASTEXITCODE -ne 0) { Die ".venv existe mais sans pip (créé par uv ?) : le supprimer ou installer uv" }
    Run $VenvPy -m pip install --quiet --require-hashes -r requirements.lock
} else { Die "ni uv ni python : voir l'étape 1" }
Run $VenvPy -c "import curl_cffi; print('curl_cffi :', curl_cffi.__version__)"

Step "4/5 Tests hors ligne"
$out = & $VenvPy -I tests/test_reels.py 2>&1 | ForEach-Object { "$_" }
if ($LASTEXITCODE -ne 0) { $out | Write-Host; Die "tests en échec (détail ci-dessus)" }
$out | Select-Object -Last 3 | Write-Host

Step "5/5 Diagnostic"
$doctor = @("doctor"); if ($Online) { $doctor += "--online" }
& $VenvPy -I reels.py @doctor
switch ($LASTEXITCODE) {
    0 { }
    5 { Die "Instagram refuse les requêtes depuis cette IP (code 5) : installation correcte, réessayer plus tard" }
    6 { Die "erreur réseau ou Instagram (code 6) : réessayer plus tard" }
    default { Die "diagnostic en échec (code $LASTEXITCODE)" }
}

if ($Link) {
    $bin = Join-Path $HOME ".local\bin"
    $target = Join-Path $bin "reels.ps1"
    $launcher = Join-Path $PSScriptRoot "reels.ps1"
    $quoted = "'" + $launcher.Replace("'", "''") + "'"
    $wrapper = "# reels (instagram-reels-cli)`r`n" +
        "if (`$MyInvocation.ExpectingInput) { `$input | & $quoted @args } else { & $quoted @args }`r`n" +
        "exit `$LASTEXITCODE"
    New-Item -ItemType Directory -Force -Path $bin -ErrorAction Stop | Out-Null
    if (Test-Path -LiteralPath $target) {
        if ((Get-Content -Raw -LiteralPath $target -ErrorAction Stop).Trim() -ne $wrapper.Trim()) {
            Die "$target existe déjà et ne pointe pas ici : le retirer soi-même ou garder $launcher"
        }
        Write-Host "lanceur déjà en place : $target"
    } else {
        Set-Content -LiteralPath $target -Value $wrapper -Encoding UTF8 -ErrorAction Stop
        Write-Host "lanceur : $target -> $launcher"
    }
    $paths = ($env:PATH -split [IO.Path]::PathSeparator) | ForEach-Object { $_.TrimEnd('\', '/') }
    if ($paths -notcontains $bin.TrimEnd('\', '/')) {
        Write-Host "attention : $bin n'est pas dans le PATH ; utiliser $target"
    }
    $policy = Get-ExecutionPolicy
    if ($OnWindows -and ($policy -eq "Restricted" -or $policy -eq "AllSigned")) {
        Write-Host "attention : la stratégie d'exécution ($policy) bloque reels.ps1. Choix de l'utilisateur :"
        Write-Host "  Set-ExecutionPolicy -Scope CurrentUser RemoteSigned   (ou lancer : powershell -ExecutionPolicy Bypass -File $launcher ...)"
    }
}
Write-Host ""
Write-Host "Installation terminée. Essayer : .\reels.ps1 help"
