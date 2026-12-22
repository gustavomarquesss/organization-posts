# Gera "Organizador de Posts.exe" nesta pasta. Precisa do Python 3.12 ou mais novo.
$ErrorActionPreference = 'Stop'
$projeto = $PSScriptRoot
$tmp = Join-Path $env:TEMP 'organizador-posts-build'
$py = Join-Path $tmp 'venv\Scripts\python.exe'
function Test-Exit { if ($LASTEXITCODE -ne 0) { throw "Falhou (codigo $LASTEXITCODE)" } }

if (-not (Test-Path $py)) { python -m venv (Join-Path $tmp 'venv'); Test-Exit }
& $py -m pip install --quiet --disable-pip-version-check -r (Join-Path $projeto 'requirements-dev.txt'); Test-Exit

Push-Location $projeto
try {
    & $py -B -c "import unittest; unittest.main(module=None, argv=['t', 'discover'])"; Test-Exit
    $icone = Join-Path $tmp 'icone.ico'
    & $py -B -c "import sys; from PySide6.QtGui import QGuiApplication; q = QGuiApplication([]); import app; assert app.icone_app().pixmap(256, 256).save(sys.argv[1])" $icone; Test-Exit
    & $py -m PyInstaller --noconfirm --clean --log-level WARN --onefile --windowed `
        --name 'Organizador de Posts' --icon $icone `
        --distpath $projeto --workpath (Join-Path $tmp 'work') --specpath $tmp `
        (Join-Path $projeto 'app.py'); Test-Exit
} finally { Pop-Location }
Write-Host 'Pronto: Organizador de Posts.exe'
