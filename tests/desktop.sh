#!/bin/sh
# Use only in an isolated test environment containing QGIS Desktop and Xvfb.
set -eu
cd "$(dirname "$0")/.."
export DSTA_LANG="${1:-en}"
export DSTA_ZIP="$PWD/dasta_service_territories-0.1.1.zip"
export DSTA_TEST="$(mktemp -d)"
export HOME="$DSTA_TEST"
export XDG_RUNTIME_DIR="$DSTA_TEST/runtime"
mkdir -m 700 "$XDG_RUNTIME_DIR"
echo "Test directory $DSTA_TEST"
rc=0
timeout 35s xvfb-run -a -s '-screen 0 1366x850x24' qgis --nologo --noversioncheck \
    --noplugins --hide-browser --profiles-path "$DSTA_TEST" --profile demo \
    --lang "$DSTA_LANG" --code "$PWD/tests/desktop.py" >"$DSTA_TEST/output" 2>&1 || rc=$?
if [ "$rc" -ne 0 ] || ! grep -q '^PASS$' "$DSTA_TEST/desktop.log"; then
    tail -25 "$DSTA_TEST/output"
    cat "$DSTA_TEST/desktop.log"
    exit 1
fi
cat "$DSTA_TEST/desktop.log"
