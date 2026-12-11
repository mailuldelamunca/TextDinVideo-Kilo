$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

$py = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"
$pyi = Join-Path $PSScriptRoot ".venv\Scripts\pyinstaller.exe"

if (-not (Test-Path $pyi)) {
    Write-Host "Instalare PyInstaller in .venv..."
    & $py -m pip install pyinstaller
}

Write-Host "Curatare build/ si dist/..."
if (Test-Path "build") { Remove-Item -Recurse -Force "build" }
if (Test-Path "dist\TextDinVideo.exe") { Remove-Item -Force "dist\TextDinVideo.exe" }

Write-Host "Construire executabil standalone TextDinVideo.exe..."
& $pyi --noconfirm --clean "TextDinVideo.spec"

$exePath = Join-Path $PSScriptRoot "dist\TextDinVideo.exe"
if (Test-Path $exePath) {
    $sizeMB = [math]::Round((Get-Item $exePath).Length / 1MB, 1)
    Write-Host "SUCCES: $exePath ($sizeMB MB)"
} else {
    throw "Executabilul nu a fost generat!"
}
