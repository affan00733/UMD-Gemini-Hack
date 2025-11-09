from typing import Dict, Any, List, Optional
from ..llm import is_vertex_enabled, generate_json_strict
from ..util_json import tolerant_parse, SCHEMA_KEYS_CONTEXT, debug_dump
from ..util_fewshot import load_examples_from_env
import json
import os

SYSTEM_PROMPT = (
    "You are a Context Agent. Return ONLY a JSON object; no extra text. Keys: demographics({age:int|null,sex:string|null,pregnancy_status:string|null,height_cm?:int|null,weight_kg?:int|null}), "
    "conditions(list of {code?,name}), medications(list of {rxnorm?,name}), allergies(list of {code?,name,reaction?}), "
    "recent_vitals({bp?,hr?,temp_c?,o2_sat?}), context_warnings(list), lifestyle({smoking_status?,alcohol_use?,exercise_freq?,diet_type?,sleep_hours?,occupation?,healthcare_access?}), "
    "reproductive({lmp?,contraception?,pregnancies?:int|null,children?:int|null,menopause_status?}), recent_changes({travel?,illness_exposure?,injuries?,recent_hospital_visits?}), "
    "history({surgeries:list,family_history:list,psych_history:list,immunizations:list}).\n"
    "Policy: Only extract and structure patient context; NEVER recommend tests, treatments, or medications."
)


def _dedupe_by_keys(items: List[Dict[str, Any]], keys: List[str]) -> List[Dict[str, Any]]:
    seen = set()
    out = []
    for it in items or []:
        ident = tuple((k, (it.get(k) or '').strip().lower()) for k in keys)
        if ident not in seen:
            seen.add(ident)
            out.append(it)
    return out


def _merge_profile_with_inferred(profile: Optional[Dict[str, Any]], inferred: Dict[str, Any]) -> Dict[str, Any]:
    if not profile:
        return inferred
    out = dict(inferred)
    # demographics
    dem = dict(inferred.get("demographics") or {})
    pd = profile.get("demographics") or {}
    for k in ("age","sex","pregnancy_status"):
        if pd.get(k) is not None:
            dem[k] = pd.get(k)
    out["demographics"] = dem
    # lists: conditions, medications, allergies
    for field, keys in (
        ("conditions", ["code","name"]),
        ("medications", ["rxnorm","name"]),
        ("allergies", ["code","name"]),
    ):
        merged = (profile.get(field) or []) + (inferred.get(field) or [])
        out[field] = _dedupe_by_keys(merged, keys)
    # recent_vitals
    rv = dict(inferred.get("recent_vitals") or {})
    prv = profile.get("recent_vitals") or {}
    rv.update({k:v for k,v in prv.items() if v is not None})
    out["recent_vitals"] = rv
    # context_warnings
    out["context_warnings"] = list({*(inferred.get("context_warnings") or []), *(profile.get("context_warnings") or [])})
    return out


def build_context(history: List[Dict[str, Any]], profile: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    if is_vertex_enabled():
        examples = load_examples_from_env("CONTEXT_FEWSHOT_PATH", max_items=5)
        raw = generate_json_strict(SYSTEM_PROMPT, json.dumps({"history": history}), examples=examples)
        debug_dump("ContextAgent", raw)
        try:
            out = tolerant_parse(raw, SCHEMA_KEYS_CONTEXT)
            # Add optional sections if present in raw JSON
            try:
                full = json.loads(raw)
                for opt in ("lifestyle","reproductive","recent_changes","history"):
                    if opt in full and opt not in out:
                        out[opt] = full.get(opt)
            except Exception:
                pass
            out["_engine"] = "vertex-gemini"
            out["_raw_len"] = len(raw)
            if os.getenv("SANARE_DEBUG"):
                out["_raw"] = raw[:1200]
            return _merge_profile_with_inferred(profile, out)
        except Exception as e:
            base: Dict[str, Any] = {"demographics":{},"conditions":[],"medications":[],"allergies":[],"recent_vitals":{},"context_warnings":[]}
            meta: Dict[str, Any] = {"_engine":"vertex-gemini","_parse_error":str(e),"_raw": raw[:1200]}
            base.update(meta)
            return _merge_profile_with_inferred(profile, base)
    base: Dict[str, Any] = {"demographics":{},"conditions":[],"medications":[],"allergies":[],"recent_vitals":{},"context_warnings":[]}
    meta2: Dict[str, Any] = {"_engine":"disabled"}
    base.update(meta2)
    return _merge_profile_with_inferred(profile, base)
