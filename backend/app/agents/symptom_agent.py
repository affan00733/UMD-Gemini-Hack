from typing import Dict, Any
import os, json
from ..llm import is_vertex_enabled, generate_json_strict
from ..util_json import tolerant_parse, SCHEMA_KEYS_SYMPTOMS, debug_dump
from ..util_fewshot import load_examples_from_env
from ..fewshot_retrieval import get_symptom_fewshots

SYSTEM_PROMPT = (
    "You are a clinical intake normalizer. Return ONLY a JSON object; do not include code fences or extra text. Keep strings ≤120 chars and lists ≤6 items. Keys: "
    "normalized_symptoms(list of {name,snomed,onset,severity,laterality,modifiers}), red_flags(list), vitals_requested(list), "
    "initial_triage_level(string one of: urgent|routine|self-care|call-emergency), followup_questions(list), assumptions(list).\n"
    "Policy: Do NOT provide medication names, dosing, or treatment instructions. Identify red flags relevant to the domain (e.g., focal neuro deficits, exertional chest pain, syncope). Ask targeted follow-ups one at a time. "
    "Each item in followup_questions MUST be a single concise patient-facing question, no apologies or meta-text (never say 'sorry' or 'I don\'t understand'), and MUST end with a question?"
)


def _sanitize_followups(out: Dict[str, Any]) -> None:
    fqs = out.get("followup_questions") or []
    cleaned = []
    for q in fqs:
        if not isinstance(q, str):
            continue
        s = q.strip()
        # Drop apologies/meta or empty
        low = s.lower()
        if not s or "sorry" in low or "i don't understand" in low or "i do not understand" in low:
            continue
        # Enforce concise question form
        if not s.endswith("?"):
            s = s.rstrip(". ") + "?"
        if len(s) > 140:
            s = s[:137].rstrip() + "?"
        if s not in cleaned:
            cleaned.append(s)
    # If nothing valid, propose sensible targeted defaults based on missing fields
    if not cleaned:
        ns = out.get("normalized_symptoms") or []
        wants = []
        # Prefer onset and severity if missing
        has_onset = any((isinstance(x, dict) and x.get("onset")) for x in ns)
        has_severity = any((isinstance(x, dict) and x.get("severity")) for x in ns)
        if not has_onset:
            wants.append("When did the symptom start?")
        if not has_severity:
            wants.append("How severe is it on a scale from 0 to 10?")
        cleaned = wants or ["Can you describe your main symptom in more detail?"]
    # Keep only a few; orchestrator will surface one at a time
    out["followup_questions"] = cleaned[:3]


def normalize_symptoms(text: str, locale: str = "en") -> Dict[str, Any]:
    if is_vertex_enabled():
        dyn_examples = get_symptom_fewshots(text)
        static_examples = load_examples_from_env("SYMPTOM_FEWSHOT_PATH", max_items=5)
        examples = dyn_examples or static_examples
        raw = generate_json_strict(SYSTEM_PROMPT, json.dumps({"text": text, "locale": locale}), examples=examples)
        debug_dump("SymptomAgent", raw)
        try:
            out = tolerant_parse(raw, SCHEMA_KEYS_SYMPTOMS)
            _sanitize_followups(out)
            out["_engine"] = "vertex-gemini"
            out["_raw_len"] = len(raw)
            out["_fewshots_used"] = len(examples or [])
            out["_fewshots_origin"] = "dynamic" if dyn_examples else ("static" if static_examples else "none")
            if os.getenv("SANARE_DEBUG_FWS"):
                out["_fewshots_examples"] = examples[:3] if examples else []
            if os.getenv("SANARE_DEBUG"):
                out["_raw"] = raw[:1200]
            return out
        except Exception as e:
            return {k: ("" if k=="initial_triage_level" else []) for k in SCHEMA_KEYS_SYMPTOMS} | {"_engine":"vertex-gemini","_parse_error":str(e),"_raw": raw[:1200],"_fewshots_used":len(examples or []),"_fewshots_origin":"dynamic" if dyn_examples else ("static" if static_examples else "none"),"_fewshots_examples": (examples[:3] if (examples and os.getenv("SANARE_DEBUG_FWS")) else [])}
    return {k: ("" if k=="initial_triage_level" else []) for k in SCHEMA_KEYS_SYMPTOMS} | {"_engine":"disabled"}
