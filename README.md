# UMD Gemini Hack - Sanare Medical Navigator

**Sanare** is an intelligent health guidance and symptom assessment web application built for the UMD Gemini Hackathon.

## Project Structure

```
UMD-Gemini-Hack/
└── backend/        # FastAPI multi-agent (Symptom, Context, Research, Explanation) + RAG + BigQuery logging
└── web-app/        # Next.js frontend (triage chat, auth, admin)
```

## Goal
Turn a user’s free-text symptom question into a grounded, cited, explainable summary: what’s likely, what’s urgent, what to do now, tailored by personal context (demographics, history, meds, allergies) — without prescribing or dosing.

## End-to-End Run (Local)

### 1. Python Backend
```bash
# From repo root
python backend/scripts/ingest_fewshots.py \
  --symptom_out backend/fewshots_symptom.jsonl \
  --explanation_out backend/fewshots_explanation.jsonl \
  --max 10

export GOOGLE_APPLICATION_CREDENTIALS="$PWD/sanare-admin-sa-key.json"
export GCP_PROJECT="encoded-copilot-476206-n0"
export VERTEX_LOCATION="us-central1"
export VERTEX_GEMINI_MODEL="gemini-2.5-pro"
export USE_VERTEX_GEMINI="true"
export SYMPTOM_FEWSHOT_PATH="backend/fewshots_symptom.jsonl"
export EXPLANATION_FEWSHOT_PATH="backend/fewshots_explanation.jsonl"

uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
```

### 2. Frontend (Next.js)
```bash
export FIREBASE_ADMIN_CREDENTIALS_PATH="/Users/afaanansari/Desktop/Study/UMD-Gemini-Hack/sanare-admin-sa-key.json"
export FIREBASE_ADMIN_PROJECT_ID="encoded-copilot-476206-n0"
export BACKEND_URL="http://127.0.0.1:8000"
cd web-app
npm install
npm run dev
```
Visit triage UI: http://localhost:3000/triage
Admin health: http://localhost:3000/api/admin/health (Firestore write smoke test)

### 3. Tests
```bash
python -m pytest -q backend/tests/test_schema.py backend/tests/test_quality.py backend/tests/test_safety.py
python -m pytest -q backend/tests/test_e2e_triage.py  # backend must be running
```

## Multi-Agent Pipeline
1. Symptom Agent: Normalizes free-text → structured symptoms (SNOMED names when possible), red flags, targeted follow-up questions (one surfaced per turn). No treatments or meds.
2. Context Agent: Extracts demographics, meds, allergies, recent vitals, optional lifestyle/reproductive/recent changes/history from prior messages and merges user provided profile.
3. Research Agent: Collects evidence (PubMed esearch/efetch + Mayo/CDC pages + FAISS RAG vector hits). Deduplicates and passes candidate docs to Gemini for structured evidence JSON (citations + coverage + limitations).
4. Explanation Agent: Synthesizes differential (likelihood bands), urgency, do-now guidance, tracking, questions for doctor, citations, disclaimer — tailored to context, avoiding over-escalation. Safety overrides finalize urgency for critical stroke/ACS patterns.

## RAG
- Embeddings: `sentence-transformers/all-MiniLM-L6-v2`
- Index: FAISS IP (normalized cosine)
- Build/append via `/rag/build` and `/rag/append` endpoints (docs stored in memory for current process)
- Queried by Research Agent to blend lexical + semantic retrieval.

## RAG Index Persistence
To speed up restarts, enable caching of the RAG FAISS index:
```bash
export RAG_INDEX_CACHE_DIR=.cache/rag
```
On startup, the backend will load `rag_index.faiss` and `rag_docs.jsonl` if present; new `build/append` calls update the cache.

## Few-Shot Examples
Generated from datasets (UCSD medical_dialog, EPFL guidelines) or minimal fallback. Stored JSONL lines: `{ "input": "<JSON>", "output": "<JSON>" }`. Paths wired via `SYMPTOM_FEWSHOT_PATH`, `EXPLANATION_FEWSHOT_PATH`.

## Dynamic Few-Shots (Diverse doctor-style cases)
1. Build corpus from static few-shots (can be extended with dataset ingestion):
```bash
python backend/scripts/build_fewshot_corpus.py \
  --symptom_src backend/fewshots_symptom.jsonl \
  --explanation_src backend/fewshots_explanation.jsonl \
  --out_symptom backend/fewshots_corpus_symptom.jsonl \
  --out_explanation backend/fewshots_corpus_explanation.jsonl
```
2. Enable dynamic retrieval and optional index caching:
```bash
export FEWSHOT_DYNAMIC_ENABLED=true
export FEWSHOT_CORPUS_PATH_SYMPTOM=backend/fewshots_corpus_symptom.jsonl
export FEWSHOT_CORPUS_PATH_EXPLANATION=backend/fewshots_corpus_explanation.jsonl
export FEWSHOT_INDEX_CACHE_DIR=.cache/fewshots
```
3. Start backend as usual; agents will inject the closest examples per query. See `_fewshots_origin` and `_fewshots_used` in agent outputs for diagnostics.

## Safety & Compliance
- Prompts forbid prescribing, dosing, specific treatment names.
- Safety overrides escalate only for validated red flags (stroke / acute coronary syndrome pattern).
- Parsing is robust (balanced braces, code-fence stripping, tolerant fallback) ensuring we keep Gemini output unmodified except for structural repair.

## Key Files
- Agents: `backend/app/agents/*.py`
- Orchestrator: `backend/app/orchestrator.py`
- LLM wrapper: `backend/app/llm.py`
- Parsing helpers: `backend/app/util_json.py`
- RAG: `backend/app/rag.py`
- Session & follow-ups: `backend/app/conversation.py`, `/turn` route in `backend/app/main.py`
- Few-shot ingest: `backend/scripts/ingest_fewshots.py`
- Frontend triage UI: `web-app/components/triage-chat.tsx`
- Firebase Admin SA only: `web-app/lib/firebase-admin.ts`

## Sample Multi-Turn (Curl)
```bash
SID=$(curl -s -X POST http://127.0.0.1:8000/session -H 'Content-Type: application/json' -d '{"user_id":"local-user"}' | jq -r '.session_id')

curl -s -X POST http://127.0.0.1:8000/turn \
  -H 'Content-Type: application/json' \
  -d "{ \"session_id\":\"$SID\", \"message\":\"Severe exertional chest pain radiating to jaw\", \"profile\":{ \"demographics\":{\"age\":55,\"sex\":\"female\"}} }" \
  | jq '.artifacts.symptoms.followup_questions, .artifacts.plan.urgency'

curl -s -X POST http://127.0.0.1:8000/turn \
  -H 'Content-Type: application/json' \
  -d "{ \"session_id\":\"$SID\", \"message\":\"Started 20 minutes ago, now short of breath\" }" \
  | jq '.artifacts.plan.differential, .artifacts.plan.urgency'
```

## Troubleshooting
- Module path error: Use `uvicorn backend.app.main:app` from repo root.
- Firestore PERMISSION_DENIED: Enable API + ensure SA roles; correct project id in env.
- Excessive 911 advice: Explanation Agent prompt tuned; verify red flags actually present. Adjust safety overrides in `conversation.py` if needed.
- JSON parse errors: Inspect `_raw` returned when `SANARE_DEBUG=1` is set.

## Future Enhancements
- Persist FAISS index & session state.
- Add BigQuery dataset/table for telemetry if env set.
- Confidence calibration (drop citations → lower likelihood band test).
- LangGraph orchestration for parallel Context + Symptom stages.

## License
This project is part of the UMD Gemini Hackathon.
