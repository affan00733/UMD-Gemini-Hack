#!/usr/bin/env bash
# Local backend setup and smoke test for Health Triage API using GCP Vertex AI Gemini
# Project: encoded-copilot-476206-n0

set -euo pipefail

PROJECT_ID="encoded-copilot-476206-n0"
LOCATION="us-central1"
# Discovery Engine (Vertex AI Search)
DE_LOCATION="global"
DE_DATASTORE="health-guidelines"
ROOT_DIR="$(cd "$(dirname "$0")" && pwd)"
BACKEND_DIR="${ROOT_DIR}/backend"
PY311_BIN="$(command -v python3.11 || true)"
PY_BIN="${PY311_BIN:-$(command -v python3)}"

if [[ -z "${PY_BIN}" ]]; then
  echo "ERROR: python3 or python3.11 not found. Install Python 3.11 (brew install python@3.11) and retry." >&2
  exit 1
fi

echo "[1/10] Set gcloud project"
gcloud config set project "${PROJECT_ID}"

echo "[2/10] Enable Vertex AI + Discovery Engine APIs"
gcloud services enable aiplatform.googleapis.com discoveryengine.googleapis.com

echo "[3/10] Authenticate ADC (browser window may open)"
gcloud auth application-default login --scopes="https://www.googleapis.com/auth/cloud-platform"

# Export env for Google GenAI SDK to target Vertex AI
export GOOGLE_GENAI_USE_VERTEXAI=true
export GOOGLE_CLOUD_PROJECT="${PROJECT_ID}"
export GOOGLE_CLOUD_LOCATION="${LOCATION}"
# Explicitly select Gemini model
export GEMINI_MODEL="${GEMINI_MODEL:-gemini-2.5-pro}"
# Vertex AI Search config so /v1/search uses it
export DISCOVERY_ENGINE_PROJECT="${PROJECT_ID}"
export DISCOVERY_ENGINE_LOCATION="${DE_LOCATION}"
export DISCOVERY_ENGINE_DATASTORE="${DE_DATASTORE}"

# Embedding model for local RAG
export EMBEDDING_MODEL="text-embedding-004"

# Use real model by default; change to true to bypass model
export MOCK_GENAI=false

# Root-level venv
echo "[4/10] Create Python venv at repository root and install requirements"
cd "${ROOT_DIR}"
if [[ ! -d .venv ]]; then
  "${PY_BIN}" -m venv .venv
fi
# shellcheck disable=SC1091
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r backend/requirements.txt

# Build RAG index (downloads datasets; may take several minutes)
echo "[5/10] Build local RAG index from Hugging Face datasets"
cd "${BACKEND_DIR}"
python -m app.rag | tee /tmp/rag_build.json || true

# Kill any existing server
if [[ -f /tmp/triage_uvicorn.pid ]] && ps -p "$(cat /tmp/triage_uvicorn.pid)" >/dev/null 2>&1; then
  echo "Killing previous Uvicorn PID $(cat /tmp/triage_uvicorn.pid)"
  kill "$(cat /tmp/triage_uvicorn.pid)" || true
  sleep 2
fi

# Start server
echo "[6/10] Start FastAPI with Uvicorn in background (MOCK_GENAI=${MOCK_GENAI}, GEMINI_MODEL=${GEMINI_MODEL})"
nohup env MOCK_GENAI="${MOCK_GENAI}" GEMINI_MODEL="${GEMINI_MODEL}" uvicorn app.main:app --host 0.0.0.0 --port 8000 >/tmp/triage_server.log 2>&1 &
echo $! >/tmp/triage_uvicorn.pid
sleep 6

echo "[7/10] Tail last 40 log lines"
set +e
tail -n 40 /tmp/triage_server.log || true
set -e

# Smoke tests
echo "[8/10] Smoke tests against local API"
set +e
curl -sS http://localhost:8000/ | jq '.' 2>/dev/null || curl -sS http://localhost:8000/
echo

# Test search endpoint (Vertex AI Search)
curl -sS "http://localhost:8000/v1/search?q=chest%20pain&k=5" | jq '.' 2>/dev/null || true
echo

# Save a basic profile
curl -sS -X POST http://localhost:8000/v1/profile \
  -H 'Content-Type: application/json' \
  -d '{"age":36,"sex":"female","pregnancy_status":"unknown","conditions":[],"meds":[],"allergies":[]}' | jq '.' 2>/dev/null || true
echo

# Run a triage request
curl -sS -X POST http://localhost:8000/v1/triage \
  -H 'Content-Type: application/json' \
  -d '{"query":"I have crushing chest pain when I exercise","locale":"en"}' | jq '.' 2>/dev/null || true
echo
set -e

echo "[9/10] Server running at http://localhost:8000"
echo "[10/10] To stop: kill $(cat /tmp/triage_uvicorn.pid)"
