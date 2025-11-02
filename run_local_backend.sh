#!/usr/bin/env bash
# One-shot local run for Health Triage API with Vertex AI (Gemini) and Vertex AI Search
# Project: encoded-copilot-476206-n0
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "$0")" && pwd)"
BACKEND_DIR="${ROOT_DIR}/backend"
PROJECT_ID="${PROJECT_ID:-encoded-copilot-476206-n0}"
REGION="${GOOGLE_CLOUD_LOCATION:-us-central1}"
DISCOVERY_LOCATION="${DISCOVERY_ENGINE_LOCATION:-global}"
DATASTORE="${DISCOVERY_ENGINE_DATASTORE:-health-guidelines}"
GEM_MODEL="${GEMINI_MODEL:-gemini-2.5-pro}"
PORT="${PORT:-8000}"

# 0) Show config
cat <<CFG
Config:
  PROJECT_ID=${PROJECT_ID}
  GOOGLE_CLOUD_LOCATION=${REGION}
  DISCOVERY_ENGINE_LOCATION=${DISCOVERY_LOCATION}
  DISCOVERY_ENGINE_DATASTORE=${DATASTORE}
  GEMINI_MODEL=${GEM_MODEL}
  PORT=${PORT}
CFG

# 1) Ensure gcloud project and APIs
if command -v gcloud >/dev/null 2>&1; then
  echo "[1/7] gcloud set project + enable APIs"
  gcloud config set project "${PROJECT_ID}" >/dev/null
  gcloud services enable aiplatform.googleapis.com discoveryengine.googleapis.com >/dev/null || true
else
  echo "gcloud not found; skipping project/API setup"
fi

# 2) Prefer ADC from user; ignore GOOGLE_APPLICATION_CREDENTIALS if set undesirably
if [[ -n "${GOOGLE_APPLICATION_CREDENTIALS:-}" ]]; then
  echo "Note: GOOGLE_APPLICATION_CREDENTIALS is set to ${GOOGLE_APPLICATION_CREDENTIALS}"
  echo "If you intend to use your user ADC, unset it: 'unset GOOGLE_APPLICATION_CREDENTIALS'"
fi

# 3) Python venv + deps
cd "${ROOT_DIR}"
if [[ ! -d .venv ]]; then
  echo "[2/7] Creating virtualenv .venv"
  python3 -m venv .venv
fi
# shellcheck disable=SC1091
source .venv/bin/activate
python -m pip install --upgrade pip >/dev/null
pip install -r backend/requirements.txt >/dev/null

# 4) Export runtime env for app
export GOOGLE_GENAI_USE_VERTEXAI=true
export GOOGLE_CLOUD_PROJECT="${PROJECT_ID}"
export GOOGLE_CLOUD_LOCATION="${REGION}"
export GEMINI_MODEL="${GEM_MODEL}"
export DISCOVERY_ENGINE_PROJECT="${PROJECT_ID}"
export DISCOVERY_ENGINE_LOCATION="${DISCOVERY_LOCATION}"
export DISCOVERY_ENGINE_DATASTORE="${DATASTORE}"
export MOCK_GENAI="${MOCK_GENAI:-false}"

# 5) Start API
cd "${BACKEND_DIR}"
# Kill existing
if [[ -f /tmp/triage_uvicorn.pid ]] && ps -p "$(cat /tmp/triage_uvicorn.pid)" >/dev/null 2>&1; then
  echo "Killing previous Uvicorn PID $(cat /tmp/triage_uvicorn.pid)"
  kill "$(cat /tmp/triage_uvicorn.pid)" || true
  sleep 2
fi

echo "[3/7] Starting FastAPI (uvicorn) on :${PORT} using GEMINI_MODEL=${GEM_MODEL} (MOCK_GENAI=${MOCK_GENAI})"
nohup uvicorn app.main:app --host 0.0.0.0 --port "${PORT}" >/tmp/triage_server.log 2>&1 &
echo $! >/tmp/triage_uvicorn.pid
sleep 6

# 6) Smoke tests
set +e
echo "[4/7] Health check /"
curl -sS "http://localhost:${PORT}/" | jq '.' 2>/dev/null || curl -sS "http://localhost:${PORT}/" || true

echo
echo "[5/7] RAG status /v1/rag/status"
curl -sS "http://localhost:${PORT}/v1/rag/status" | jq '.' 2>/dev/null || true

echo
if [[ -n "${DISCOVERY_ENGINE_DATASTORE}" ]]; then
  echo "Search via Vertex AI Search /v1/search?q=fever&k=3"
  curl -sS "http://localhost:${PORT}/v1/search?q=fever&k=3" | jq '.' 2>/dev/null || true
fi

echo
echo "[6/7] Save a basic profile"
curl -sS -X POST "http://localhost:${PORT}/v1/profile" \
  -H 'Content-Type: application/json' \
  -d '{"age":36,"sex":"female","pregnancy_status":"unknown","conditions":[],"meds":[],"allergies":[]}' | jq '.' 2>/dev/null || true

echo
echo "[7/7] Run a triage request (will invoke Gemini ${GEM_MODEL} unless MOCK_GENAI=true)"
curl -sS -X POST "http://localhost:${PORT}/v1/triage" \
  -H 'Content-Type: application/json' \
  -d '{"query":"I have crushing chest pain when I exercise","locale":"en"}' | jq '.' 2>/dev/null || true
set -e

echo
echo "Server running at http://localhost:${PORT}"
echo "To view logs: tail -n +1 -f /tmp/triage_server.log"
echo "To stop: kill \$(cat /tmp/triage_uvicorn.pid)"
