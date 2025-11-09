from typing import Dict, Any, List, Optional
from .agents.context_agent import build_context
from .agents.symptom_agent import normalize_symptoms
from .agents.research_agent import retrieve_evidence
from .agents.explanation_agent import synthesize

# Simple sequential orchestrator; can be replaced with LangGraph StateGraph

def run_pipeline(history: List[Dict[str, Any]], locale: str = "en", profile: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    user_text = ""
    for m in reversed(history):
        if m.get("role") == "user":
            user_text = m.get("content", "")
            break
    errors = {}
    try:
        symptoms = normalize_symptoms(user_text, locale=locale)
    except Exception as e:
        symptoms = {"_engine":"error","_error":str(e)}
        errors["symptoms"] = str(e)
    try:
        context = build_context(history, profile=profile)
    except Exception as e:
        context = {"_engine":"error","_error":str(e)}
        errors["context"] = str(e)
    try:
        evidence = retrieve_evidence(symptoms, context)
    except Exception as e:
        evidence = {"_engine":"error","_error":str(e)}
        errors["evidence"] = str(e)
    try:
        plan = synthesize(symptoms, context, evidence)
    except Exception as e:
        plan = {"_engine":"error","_error":str(e)}
        errors["plan"] = str(e)

    meta = {
        "symptom_engine": symptoms.get("_engine", "unknown"),
        "explanation_engine": plan.get("_engine", "unknown"),
        "errors_present": bool(errors),
    }
    if errors:
        meta["errors"] = errors
    return {"context": context, "symptoms": symptoms, "evidence": evidence, "plan": plan, "meta": meta}
