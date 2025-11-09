from fastapi import FastAPI, Response
from pydantic import BaseModel
from typing import List, Dict, Any
from .orchestrator import run_pipeline
from .storage import log_triage
from .conversation import create_session, get_session, append_message, apply_safety_overrides
from .rag import build_index, query_index
from .agents.symptom_agent import normalize_symptoms
import os
import traceback
import json
import re

app = FastAPI(title="Sanare Backend", version="0.1.0")

class ChatMessage(BaseModel):
    role: str
    content: str

class TriageRequest(BaseModel):
    history: List[ChatMessage]
    locale: str = "en"
    uid: str | None = None
    profile: Dict[str, Any] | None = None

class NewSessionRequest(BaseModel):
    user_id: str | None = None

class TurnRequest(BaseModel):
    session_id: str
    message: str
    profile: Dict[str, Any] | None = None

class RAGBuildRequest(BaseModel):
    documents: List[Dict[str, Any]]

class RAGQueryRequest(BaseModel):
    text: str
    top_k: int = 3

class RAGAppendRequest(BaseModel):
    documents: List[Dict[str, Any]]

class FewshotDebugRequest(BaseModel):
    text: str
    locale: str = "en"

@app.get("/health")
async def health():
    return {"ok": True}

@app.post("/triage")
async def triage(req: TriageRequest):
    try:
        payload = run_pipeline([m.model_dump() for m in req.history], locale=req.locale, profile=req.profile)
    except Exception as e:
        tb = traceback.format_exc()[:2000]
        return Response(content=json.dumps({"error":"pipeline_failed_stage","detail":str(e),"trace":tb}), status_code=500, media_type="application/json")
    if os.getenv("SANARE_DEBUG"):
        import os as _os
        print("[Triagelog] USE_VERTEX_GEMINI=", _os.getenv("USE_VERTEX_GEMINI"))
        print("[Triagelog] Model=", _os.getenv("VERTEX_GEMINI_MODEL"))
        print("[Triagelog] Meta=", payload.get("meta"))

    symptoms = payload["symptoms"]
    followups_full = symptoms.get("followup_questions") or []
    # Restrict artifacts to a single surfaced follow-up
    first_followup = followups_full[0] if followups_full else None
    payload["symptoms"]["followup_questions"] = [first_followup] if first_followup else []

    assistant_text = []
    if first_followup:
        assistant_text.append("Thanks for sharing. To help me narrow this down, a quick question:")
        assistant_text.append(f"Follow-up: {first_followup}")
    else:
        plan = payload.get("plan") or {}
        diff = plan.get("differential") or []
        if diff:
            top = diff[:2]
            assistant_text.append("Here's a brief summary of what may be going on:")
            assistant_text.append("Top considerations: " + "; ".join(f"{d.get('condition')} ({d.get('likelihood')})" for d in top))
        else:
            assistant_text.append("I couldn't determine follow-ups right now. Please share more details about your main symptom.")

    last_user = next((m.content for m in req.history[::-1] if m.role == 'user'), "")
    try:
        log_triage(req.uid, req.locale, last_user, payload)
    except Exception as e:
        print("[Sanare] BQ logging skipped:", e)

    # Return artifacts as-is; UI decides how to render plan details later
    return {"assistant": "\n".join(assistant_text), "artifacts": payload, "meta": payload.get("meta", {})}

@app.post("/session")
async def new_session(req: NewSessionRequest):
    st = create_session(req.user_id)
    return st.to_public()

# Helper functions for follow-up dedupe and completion assessment
STOP_WORDS = {"the","and","you","your","have","are","can","any","do","is","it"}

def norm_tokens(q: str) -> set[str]:
    return {t for t in re.findall(r"[a-zA-Z0-9]+", q.lower()) if len(t) > 2 and t not in STOP_WORDS}

CHEST_PAIN_SYNONYMS = {"chest","pain","pressure","discomfort","tightness"}

# Normalize a "next_steps" field (which may be a list or a string) into a single clean sentence
SENTENCE_SPLIT = re.compile(r"[\n\.;]+")
BULLET_TRIM = re.compile(r"^[\-•\*\s]+")

def first_actionable_step(raw: Any) -> str | None:
    if isinstance(raw, list):
        for s in raw:
            if isinstance(s, str):
                s2 = BULLET_TRIM.sub("", s).strip()
                if s2:
                    return s2
        return None
    if isinstance(raw, str):
        txt = BULLET_TRIM.sub("", raw).strip()
        for part in SENTENCE_SPLIT.split(txt):
            p = part.strip()
            if p:
                return p
    return None

def is_semantic_duplicate(existing: List[str], candidate: str) -> bool:
    c_low = candidate.lower().strip('?').strip()
    c_tokens = norm_tokens(c_low)
    # direct substring/synonym heuristic
    for ex in existing:
        ex_low = ex.lower().strip('?').strip()
        if ex_low == c_low:
            return True
        # Overlapping chest pain semantics
        ex_tokens = norm_tokens(ex_low)
        if CHEST_PAIN_SYNONYMS & ex_tokens and CHEST_PAIN_SYNONYMS & c_tokens:
            # If >50% overlap of informative tokens treat as duplicate
            inter = len(c_tokens & ex_tokens)
            union = len(c_tokens | ex_tokens) or 1
            if inter / union >= 0.5:
                return True
        # substring containment ignoring punctuation
        if ex_low in c_low or c_low in ex_low:
            if CHEST_PAIN_SYNONYMS & (ex_tokens | c_tokens):
                return True
    return False

def chest_pain_complete(symptoms: Dict[str, Any], plan: Dict[str, Any], asked_followups: int) -> bool:
    ns = symptoms.get("normalized_symptoms") or []
    chest_present = any(isinstance(s, dict) and 'chest' in (s.get('name') or '').lower() for s in ns)
    if not chest_present:
        return False
    # onset or severity captured?
    onset_present = any((isinstance(s, dict) and s.get('onset')) for s in ns)
    severity_present = any((isinstance(s, dict) and s.get('severity')) for s in ns)
    modifiers_present = any((isinstance(s, dict) and (s.get('modifiers'))) for s in ns)
    diff = plan.get("differential") or []
    diff_present = len(diff) > 0
    # red flag context present?
    red_flags = symptoms.get("red_flags") or []
    sob_flag = any("short" in rf.lower() and "breath" in rf.lower() for rf in red_flags)
    # Completion conditions: have chest pain plus (onset or severity) plus either modifiers/red flags/differential or >=2 followups asked
    if chest_present and (onset_present or severity_present) and (modifiers_present or sob_flag or diff_present or asked_followups >= 2):
        return True
    # Also if differential already includes an ACS condition high likelihood
    for d in diff:
        if 'coronary' in (d.get('condition','').lower()) and d.get('likelihood','').lower() in {'high','very high'}:
            return True
    return False

# Fabricate a sensible default follow-up when the model provides none
def default_followup(symptoms: Dict[str, Any]) -> str:
    try:
        ns = symptoms.get("normalized_symptoms") or []
        names = [((s or {}).get("name") or "").lower() for s in ns if isinstance(s, dict)]
        if any("chest" in n for n in names):
            return "When did this chest pain start?"
        if any("cough" in n for n in names):
            return "How long have you had the cough?"
        if any("weakness" in n or "speech" in n for n in names):
            return "When did these symptoms begin?"
    except Exception:
        pass
    return "When did this start?"

# Add helper to derive default follow-up directly from latest user message when symptoms sparse
DOMAIN_HINTS = [
    (re.compile(r"\bchest pain|pressure|tightness\b", re.I), "When did this chest pain start?"),
    (re.compile(r"\bcough\b", re.I), "How long have you had the cough?"),
    (re.compile(r"\b(feel|feeling) off\b", re.I), "Can you describe what 'feeling off' means to you?"),
    (re.compile(r"\bweakness|slurred speech|face droop|facial droop\b", re.I), "When did these symptoms begin?"),
    (re.compile(r"\babdominal|stomach pain|belly pain\b", re.I), "Where exactly is the abdominal pain located and when did it start?"),
]

def derive_default_followup_from_text(user_text: str) -> str:
    for rx, q in DOMAIN_HINTS:
        if rx.search(user_text or ""):
            return q
    return "When did this start?"

@app.post("/turn")
async def turn(req: TurnRequest):  # type: ignore[override]
    st = get_session(req.session_id)
    if not st:
        return Response(content=json.dumps({"error":"session_not_found"}), status_code=404, media_type="application/json")

    append_message(st, "user", req.message)
    last_user_text = req.message
    hist = st.messages[-50:]

    last_followup = st.followups_pending[-1] if st.followups_pending else None
    msg_clean = (req.message or "").strip()
    is_terse = (len(msg_clean) <= 6) or msg_clean.isdigit()
    if last_followup and is_terse and hist and hist[-1].get("role") == "user":
        augmented = f"Answer to follow-up '{last_followup}': {msg_clean}"
        hist = hist[:-1] + [{"role": "user", "content": augmented}]

    payload = run_pipeline(hist, locale="en", profile=req.profile)
    st.symptoms = payload["symptoms"]
    st.context = payload["context"]
    st.evidence = payload["evidence"]
    st.plan = payload["plan"]
    apply_safety_overrides(st.symptoms, st.plan)
    st.urgency = st.plan.get("urgency")

    followups_raw = st.symptoms.get("followup_questions", []) or []
    completed = chest_pain_complete(st.symptoms, st.plan, len(st.followups_pending))

    # Force at least one follow-up before allowing completion
    if len(st.followups_pending) == 0:
        completed = False

    filtered: List[str] = []
    if not completed:
        for q in followups_raw:
            if not isinstance(q, str):
                continue
            if is_semantic_duplicate(st.followups_pending, q):
                continue
            if st.followups_pending and q.strip() == st.followups_pending[-1].strip():
                continue
            filtered.append(q)

    surfaced = None
    if not completed and len(st.followups_pending) < 5:
        if filtered:
            surfaced = filtered[0]
        else:
            if len(st.followups_pending) == 0:
                # fallback derive from normalized symptom names first, then raw text
                surfaced = default_followup(st.symptoms) or derive_default_followup_from_text(last_user_text)
        if surfaced:
            st.followups_pending.append(surfaced)

    # Update payload followups to single surfaced if collecting
    if surfaced:
        payload["symptoms"]["followup_questions"] = [surfaced]
    else:
        payload["symptoms"]["followup_questions"] = []

    summary_lines: List[str] = []
    collecting = bool(surfaced)
    if collecting:
        summary_lines.append(f"Follow-up: {surfaced}")
    else:
        diff = st.plan.get("differential") or []
        if diff:
            top = diff[:2]
            summary_lines.append("Top considerations: " + "; ".join(f"{d.get('condition')} ({d.get('likelihood')})" for d in top))
        nexts: List[str] = []
        for d in (st.plan.get("differential") or [])[:2]:
            step = first_actionable_step(d.get("next_steps"))
            if step and step not in nexts:
                nexts.append(step)
        if nexts:
            summary_lines.append("Suggested next steps: " + "; ".join(nexts))
        if not diff and not nexts:
            summary_lines.append("Please share more detail about the symptom (onset, severity, associated features).")

    summary_text = "\n".join(summary_lines) or (surfaced or "")
    append_message(st, "assistant", summary_text)
    payload["meta"] = {"collecting": collecting, "followups_total": len(st.followups_pending), "completed": not collecting}
    return {"state": st.to_public(), "artifacts": payload}

# Re-add RAG and debug endpoints if missing
@app.post("/rag/build")
async def rag_build(req: RAGBuildRequest):
    build_index(req.documents)
    return {"ok": True, "count": len(req.documents)}

@app.post("/rag/query")
async def rag_query(req: RAGQueryRequest):
    results = query_index(req.text, req.top_k)
    return {"results": results}

@app.post("/rag/append")
async def rag_append(req: RAGAppendRequest):
    from .rag import append_to_index
    append_to_index(req.documents)
    return {"ok": True, "appended": len(req.documents)}

@app.post("/debug/fewshots")
async def debug_fewshots(req: FewshotDebugRequest):
    out = normalize_symptoms(req.text, req.locale)
    return {
        "fewshots_origin": out.get("_fewshots_origin"),
        "fewshots_used": out.get("_fewshots_used"),
        "engine": out.get("_engine"),
    }
