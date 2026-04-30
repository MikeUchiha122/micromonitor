#!/usr/bin/env bash
# MicroMonitor-RT — quick launcher
# Usage: bash start.sh [host] [port]
set -e

HOST="${1:-127.0.0.1}"
PORT="${2:-8088}"
DIR="$(cd "$(dirname "$0")" && pwd)"

echo "==> MicroMonitor-RT"
echo "    Host: $HOST  Port: $PORT"
echo "    Dir : $DIR"
echo ""

cd "$DIR"

# Create virtualenv if missing
if [ ! -d ".venv" ]; then
  echo "==> Creating virtual environment..."
  python3 -m venv .venv
fi

source .venv/bin/activate

# Install / upgrade deps silently
pip install -q --upgrade pip
pip install -q -r requirements.txt

echo "==> Starting server → http://$HOST:$PORT"
# Open dashboard in default browser ~2s after server boots; silent on headless / no browser.
( sleep 2 && .venv/bin/python -c "import webbrowser; webbrowser.open('http://localhost:$PORT')" ) >/dev/null 2>&1 &
uvicorn main:app --host "$HOST" --port "$PORT" --log-level info
