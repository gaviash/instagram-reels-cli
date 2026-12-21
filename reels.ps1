# Lance la CLI dans le venv du projet (Windows PowerShell 5.1+, PowerShell 7 ; aussi pwsh sous Linux et macOS).
# Les arguments passent directement à python.exe, sans cmd.exe : aucune réinterprétation de & | % ".
# Entrée de tube transmise à Python (reels.ps1 search x --urls | reels.ps1 meta -), sortie lue en UTF-8.
$py = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"
if (-not (Test-Path -LiteralPath $py)) { $py = Join-Path $PSScriptRoot ".venv/bin/python" }
if (-not (Test-Path -LiteralPath $py)) {
    [Console]::Error.WriteLine('{"error":"installation incomplète : lancer install.ps1","exit":8}')
    exit 8
}
$script = Join-Path $PSScriptRoot "reels.py"
$utf8 = New-Object System.Text.UTF8Encoding $false
$savedOut = $OutputEncoding
$savedConsole = $null
try { $savedConsole = [Console]::OutputEncoding; [Console]::OutputEncoding = $utf8 } catch { }  # hôte sans console
$OutputEncoding = $utf8
try {
    if ($MyInvocation.ExpectingInput) { $input | & $py -I $script @args } else { & $py -I $script @args }
    $code = $LASTEXITCODE
} finally {
    $OutputEncoding = $savedOut
    if ($savedConsole) { try { [Console]::OutputEncoding = $savedConsole } catch { } }
}
exit $code
