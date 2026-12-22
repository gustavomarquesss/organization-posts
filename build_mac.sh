#!/bin/bash
# Gera "Organizador de Posts.app" e o .zip em dist/. Rodar em um Mac com macOS 14 ou mais
# novo e o Python 3.12+ de python.org (universal: serve para Apple Silicon e Intel).
set -euo pipefail
cd "$(dirname "$0")"
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT

python3 -m venv "$tmp/venv"
py="$tmp/venv/bin/python"
"$py" -m pip install --quiet --disable-pip-version-check -r requirements-dev.txt
"$py" -B -m unittest

QT_QPA_PLATFORM=offscreen "$py" -B -c "import sys; from PySide6.QtGui import QGuiApplication; q = QGuiApplication([]); import app; assert app.icone_app().pixmap(256, 256).save(sys.argv[1])" "$tmp/icone.png"
sips -s format icns "$tmp/icone.png" --out "$tmp/icone.icns" > /dev/null

"$py" -m PyInstaller --noconfirm --clean --log-level WARN --windowed \
    --name 'Organizador de Posts' --icon "$tmp/icone.icns" --target-arch universal2 \
    --osx-bundle-identifier com.gustavomarquesss.organizador-posts \
    --distpath dist --workpath "$tmp/work" --specpath "$tmp" "$PWD/app.py"
ditto -c -k --keepParent 'dist/Organizador de Posts.app' 'dist/Organizador de Posts - Mac.zip'
echo 'Pronto: dist/Organizador de Posts - Mac.zip'
