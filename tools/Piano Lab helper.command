#!/bin/bash
# Double-click in Finder to start the Piano Lab helper (docs/import-spec.md section 7).
# Close this window to stop it.
cd "$(dirname "$0")/.." || exit 1
export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"
PORT=47811
PAGE="https://francescocompa.github.io/piano-lab/?helper=$PORT"

if curl -s -m 1 -H "Host: 127.0.0.1:$PORT" "http://127.0.0.1:$PORT/api/health" | grep -q piano-lab-helper; then
  echo "The Piano Lab helper is already running. Opening the page."
  open "$PAGE"
  exit 0
fi
if [ ! -x .venv/bin/python ]; then
  echo "No .venv in $(pwd). Set it up first (STATE.md, Hard-won gotchas)."; read -r -p "Press Return to close."; exit 1
fi
if ! command -v ffmpeg >/dev/null; then
  echo "ffmpeg is missing: brew install ffmpeg"; read -r -p "Press Return to close."; exit 1
fi

.venv/bin/python tools/server.py --port "$PORT" &
PID=$!
trap 'kill $PID 2>/dev/null' EXIT INT TERM HUP
for _ in $(seq 1 50); do
  if curl -s -m 1 "http://127.0.0.1:$PORT/api/health" | grep -q piano-lab-helper; then break; fi
  sleep 0.2
done
open "$PAGE"
echo "Piano Lab helper is running. Close this window to stop it."
wait $PID
