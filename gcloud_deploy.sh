#!/usr/bin/env bash
# gcp_local_backend_setup.sh
# Local backend test runner for Health Triage Demo using GCP Vertex AI Gemini.
# Usage:
#   bash gcp_local_backend_setup.sh

set -euo pipefail

# --- Config ---
PROJECT_ID="encoded-copilot-476206-n0"
LOCATION="us-central1"   # Vertex AI location
PYTHON="python3"
ROOT_DIR="$(pwd)"
BACKEND_DIR="${ROOT_DIR}/gcp_health_project/backend"

echo "[1/7] Set GCP project"
gcloud config set project "${PROJECT_ID}"

echo "[2/7] Enable required APIs (Vertex AI)"
gcloud services enable aiplatform.googleapis.com

echo "[3/7] Authenticate Application Default Credentials (opens browser)"
# If you prefer a service account, comment this and export GOOGLE_APPLICATION_CREDENTIALS to your key JSON.
gcloud auth application-default login --scopes="https://www.googleapis.com/auth/cloud-platform"

echo "[4/7] Export environment for Google Gen AI SDK on Vertex AI"
export GOOGLE_GENAI_USE_VERTEXAI=true
export GOOGLE_CLOUD_PROJECT="${PROJECT_ID}"
export GOOGLE_CLOUD_LOCATION="${LOCATION}"

echo "[5/7] Python venv + deps"
cd "${BACKEND_DIR}"
if [ ! -d ".venv" ]; then
  ${PYTHON} -m venv .venv
fi
# shellcheck disable=SC1091
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt

echo "[6/7] Start FastAPI (Uvicorn) in background"
# Kill any prior instance
if [ -f /tmp/triage_uvicorn.pid ] && ps -p "$(cat /tmp/triage_uvicorn.pid)" >/dev/null 2>&1; then
  kill "$(cat /tmp/triage_uvicorn.pid)" || true
  sleep 2
fi
nohup uvicorn app.main:app --host 0.0.0.0 --port 8000 >/tmp/triage_server.log 2>&1 &
echo $! >/tmp/triage_uvicorn.pid
sleep 5
echo "Uvicorn PID: $(cat /tmp/triage_uvicorn.pid)"
echo "Logs: /tmp/triage_server.log"

echo "[7/7] Smoke tests against local API"
set +e
echo "- Health check:"
curl -sS http://localhost:8000/ | sed 's/.*/  &/'
echo
echo "- Triage test:"
curl -sS -X POST http://localhost:8000/v1/triage \
  -H 'Content-Type: application/json' \
  -d '{"query":"I have crushing chest pain when I exercise","locale":"en"}' | sed 's/.*/  &/'
echo
set -e

echo "Done. Server running on http://localhost:8000"
echo "To stop: kill \$(cat /tmp/triage_uvicorn.pid)"
