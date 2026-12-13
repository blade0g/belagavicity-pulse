#!/usr/bin/env bash
# Belagavi CityPulse one-command launcher (Mac/Linux). Run from the project root:  bash start.sh
set -e
cd "$(dirname "$0")"
command -v python3 >/dev/null || { echo "Install Python 3.12"; exit 1; }
command -v npm >/dev/null || { echo "Install Node.js 18+"; exit 1; }
if [ ! -x backend/.venv/bin/python ]; then
  echo "[1/3] Creating backend environment (first run only)..."
  python3 -m venv backend/.venv
  grep -vi ultralytics backend/requirements.txt > backend/req_tmp.txt
  backend/.venv/bin/python -m pip install -r backend/req_tmp.txt
  rm backend/req_tmp.txt
fi
[ -f backend/.env ] || cp backend/.env.example backend/.env
[ -f frontend/.env.local ] || cp frontend/.env.example frontend/.env.local
[ -d frontend/node_modules/gsap ] || { echo "[2/3] Installing frontend packages..."; (cd frontend && npm install --no-audit --no-fund); }
echo "[3/3] Starting servers..."
trap 'kill 0' EXIT
(cd backend && .venv/bin/python -m uvicorn app.main:app --port 4010) &
(cd frontend && npm run dev) &
echo "  Backend API docs : http://localhost:4010/docs"
echo "  App              : http://localhost:3010"
wait
