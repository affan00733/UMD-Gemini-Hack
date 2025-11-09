# Sanare Backend (FastAPI + Multi-Agent Orchestration)

This backend implements a multi-agent triage pipeline orchestrated via LangGraph.

## Agents
- Context Agent: builds/merges context profile (demographics, conditions, meds, allergies, vitals)
- Symptom Agent: normalizes user free-text into structured symptom JSON (SNOMED/ICD when possible), flags red flags
- Research Agent: retrieves evidence from PubMed and curated consumer sources (Mayo/CDC/NIH) using a hybrid RAG (BM25 + vectors)
- Explanation Agent: synthesizes evidence and symptoms/context into differential, urgency, and guidance

Outputs are logged (optionally) into BigQuery for analytics.

## Quick start

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# Use your service account key
export GOOGLE_APPLICATION_CREDENTIALS="$(pwd)/../sanare-admin-sa-key.json"
export GCP_PROJECT="encoded-copilot-476206-n0"

# Optional BigQuery settings
export BIGQUERY_DATASET="sanare"
export BIGQUERY_TABLE="triage_logs"

# Run dev server
uvicorn app.main:app --reload --port 8000
```

Test:
```bash
curl -s http://localhost:8000/health | jq
curl -s -X POST http://localhost:8000/triage \
 -H 'Content-Type: application/json' \
 -d '{"history":[{"role":"user","content":"I have severe chest pain with exertion for 2 hours"}],"locale":"en"}' | jq
```

## Data pipeline (RAG)
- Curate ~150–300 consumer-safe pages (Mayo/CDC/NIH) per symptom cluster
- Ingest: HTML → Markdown → chunk → embed (sentence-transformers) → store (FAISS)
- PubMed: E-utilities queries (ESearch/EFetch); cache abstracts by PMID
- Rank: vector top-k blended with BM25; rerank cross-encoder (optional)
- Cite: include title, publisher, url, accessed_at in output

## BigQuery setup
```bash
bq --project_id=$GCP_PROJECT mk --dataset $BIGQUERY_DATASET
bq --project_id=$GCP_PROJECT mk \
  --table $BIGQUERY_DATASET.$BIGQUERY_TABLE \
  uid:STRING,timestamp:TIMESTAMP,locale:STRING,raw_input:STRING,context:JSON,symptoms:JSON,evidence:JSON,plan:JSON
```

## Optional: Use Vertex AI (Gemini) for Agents
This backend can call Gemini on Vertex AI using your service account (no API key).

Enable with env vars:

```bash
export USE_VERTEX_GEMINI=true
export GCP_PROJECT=encoded-copilot-476206-n0
export VERTEX_LOCATION=us-central1
export VERTEX_GEMINI_MODEL=gemini-1.5-flash-002
# Service account ADC already set:
export GOOGLE_APPLICATION_CREDENTIALS="$(pwd)/../sanare-admin-sa-key.json"
```

- SymptomAgent: switches from heuristic regex to Gemini JSON normalization
- ExplanationAgent: synthesizes plan JSON with Gemini
- If a call fails, it safely falls back to heuristics

Verify which engine executed by inspecting the response:
- `artifacts.meta.symptom_engine`
- `artifacts.meta.explanation_engine`

Example:
```bash
curl -s -X POST http://localhost:8000/triage \
 -H 'Content-Type: application/json' \
 -d '{"history":[{"role":"user","content":"I have severe chest pain with exertion for 2 hours"}],"locale":"en"}' | jq '.meta, .artifacts.meta'
```
