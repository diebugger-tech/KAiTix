# server-bauen.sh - baut den KAiTix-Server für das Desktop-Paket (PyInstaller).
# Kein Shebang und kein Ausrufezeichen (Regel: zsh History Expansion). Aufruf:
#
#   sh desktop/pakete/server-bauen.sh [PYTHON]
#
# PYTHON: Python 3.13 für die Build-Umgebung (Standard: python3). Ergebnis:
# desktop/pakete/dist/kaitix-server/ (Linux: kaitix-server, Windows: kaitix-server.exe).
# Voraussetzung: frontend/build ist gebaut (cd frontend && npm ci && npm run build).

set -eu

ROOT=$(cd "$(dirname "$0")/../.." && pwd)
HIER="$ROOT/desktop/pakete"
PYTHON="${1:-python3}"
VENV="$HIER/.venv-bau"

if [ -f "$ROOT/frontend/build/index.html" ]; then
  :
else
  echo "frontend/build fehlt: erst cd frontend && npm ci && npm run build" >&2
  exit 1
fi

if [ -d "$VENV" ]; then
  :
else
  "$PYTHON" -m venv "$VENV"
fi
if [ -x "$VENV/bin/python" ]; then
  VPY="$VENV/bin/python"
else
  VPY="$VENV/Scripts/python.exe"  # Windows
fi

# requirements.txt als Constraints: gleiche Versionen wie in der Entwicklung.
# pip nimmt in Constraints keine Extras (testcontainers[mysql]), daher ohne [..].
sed 's/\[[^]]*\]//' "$ROOT/requirements.txt" > "$HIER/constraints.txt"
"$VPY" -m pip install --disable-pip-version-check -q \
  -r "$HIER/requirements-paket.txt" -c "$HIER/constraints.txt" "pyinstaller==6.22.3"

cd "$HIER"
"$VPY" -m PyInstaller --noconfirm --clean --distpath "$HIER/dist" --workpath "$HIER/build" \
  "$HIER/kaitix-server.spec"
echo "Fertig: $HIER/dist/kaitix-server"
