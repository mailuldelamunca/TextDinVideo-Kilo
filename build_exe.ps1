$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

$py = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"
$pyi = Join-Path $PSScriptRoot ".venv\Scripts\pyinstaller.exe"

if (-not (Test-Path $pyi)) {
    Write-Host "Instalare PyInstaller in .venv..."
    & $py -m pip install pyinstaller
}

Write-Host "Curatare build/ si executabil vechi..."
if (Test-Path "build") { Remove-Item -Recurse -Force "build" }
if (Test-Path "dist\TextDinVideoLite.exe") { Remove-Item -Force "dist\TextDinVideoLite.exe" }

Write-Host "Construire TextDinVideoLite.exe (un singur fisier, doar procesor)..."
# PyInstaller scrie mesajele INFO pe stderr; in PowerShell 5.1 cu "Stop" asta ar opri scriptul
$ErrorActionPreference = "Continue"
cmd /c "`"$pyi`" --noconfirm --clean TextDinVideo.spec 2>&1"
$ErrorActionPreference = "Stop"
if ($LASTEXITCODE -ne 0) { throw "PyInstaller a esuat (cod $LASTEXITCODE)" }

$exePath = Join-Path $PSScriptRoot "dist\TextDinVideoLite.exe"
if (Test-Path $exePath) {
    $sizeMB = [math]::Round((Get-Item $exePath).Length / 1MB, 1)
    Write-Host "SUCCES: $exePath ($sizeMB MB)"
} else {
    throw "Executabilul nu a fost generat!"
}
