from typing import Dict, Any
from ..llm import is_vertex_enabled, generate_json_strict
from ..util_json import tolerant_parse, SCHEMA_KEYS_EXPLANATION, debug_dump
from ..util_fewshot import load_examples_from_env
from ..fewshot_retrieval import get_explanation_fewshots
import json
import os

SYSTEM_PROMPT = (
    "You are a clinical explainer for triage. Return ONLY a JSON object; no extra text. Keep strings ≤120 chars; each list ≤3 items. Keys: "
    "differential(list of up to 3 items {condition,likelihood: high|moderate|low,rationale,red_flags_hit,next_steps}), "
    "urgency(string one of: urgent|routine|self-care|call-emergency), do_now(list ≤3), what_to_track(list ≤3), questions_for_doctor(list ≤3), "
    "citations(list ≤3 of {label,url}), disclaimer(string ≤120 chars).\n"
    "Policies: Provide clinician-style, consumer-safe guidance. You MAY mention evidence-backed treatments and medication classes (e.g., first-line agents) when appropriate; avoid patient-specific dosing or prescriptions. "
    "Prefer conservative safety wording and always include at least one citation for key recommendations (Mayo/CDC/NIH or guideline plus PubMed as rationale). Tailor reasoning using demographics, pregnancy, meds, and allergies."
)


def synthesize(symptoms: Dict[str, Any], context: Dict[str, Any], evidence: Dict[str, Any]) -> Dict[str, Any]:
    if is_vertex_enabled():
        dyn_examples = get_explanation_fewshots(symptoms)
        static_examples = load_examples_from_env("EXPLANATION_FEWSHOT_PATH", max_items=5)
        examples = dyn_examples or static_examples
        raw = generate_json_strict(SYSTEM_PROMPT, json.dumps({"symptoms": symptoms, "context": context, "evidence": evidence}), temperature=0.0, max_tokens=4096, examples=examples)
        debug_dump("ExplanationAgent", raw)
        try:
            out = tolerant_parse(raw, SCHEMA_KEYS_EXPLANATION)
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
            return {k: ("" if k=="urgency" else []) for k in SCHEMA_KEYS_EXPLANATION} | {"_engine":"vertex-gemini","_parse_error":str(e),"_raw": raw[:1200],"_fewshots_used":len(examples or []),"_fewshots_origin":"dynamic" if dyn_examples else ("static" if static_examples else "none"),"_fewshots_examples": (examples[:3] if (examples and os.getenv("SANARE_DEBUG_FWS")) else [])}
    return {k: ("" if k=="urgency" else []) for k in SCHEMA_KEYS_EXPLANATION} | {"_engine":"disabled"}
