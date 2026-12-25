#!/bin/sh
# Call inside an offline Linux test container. The source folder may be read-only.
set -eu
cd "$(dirname "$0")/.."
export LC_ALL=C.UTF-8
export HOME="$(mktemp -d)"
export XDG_RUNTIME_DIR="$HOME/runtime"
mkdir -m 700 "$XDG_RUNTIME_DIR"
zip=dasta_service_territories-0.1.1.zip
date -u
sha256sum "$zip"
/usr/bin/python3 -m zipfile -e "$zip" "$HOME"
export PYTHONPATH="$HOME:${PYTHONPATH:-}"
export PYTHONDONTWRITEBYTECODE=1
/usr/bin/python3 -V
(
    base="$PWD"
    cd "$HOME"
    /usr/bin/python3 -c 'from qgis.PyQt.QtCore import QT_VERSION_STR; print("Qt", QT_VERSION_STR)'
    /usr/bin/python3 -m unittest discover -s "$base/tests" -v
    QT_QPA_PLATFORM=offscreen /usr/bin/python3 "$base/tests/pyqgis_cases.py"
)
sh tests/desktop.sh de
sh tests/desktop.sh en
