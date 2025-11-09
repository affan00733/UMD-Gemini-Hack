import json
from app.util_json import SCHEMA_KEYS_SYMPTOMS, SCHEMA_KEYS_CONTEXT, SCHEMA_KEYS_EVIDENCE, SCHEMA_KEYS_EXPLANATION

def has_keys(obj, keys):
    return all(k in obj for k in keys)

# Minimal synthetic objects to validate schema presence

def test_symptoms_schema():
    obj = {
        "normalized_symptoms": [],
        "red_flags": [],
        "vitals_requested": [],
        "initial_triage_level": "",
        "followup_questions": [],
        "assumptions": []
    }
    assert has_keys(obj, SCHEMA_KEYS_SYMPTOMS)

def test_context_schema():
    obj = {
        "demographics": {},
        "conditions": [],
        "medications": [],
        "allergies": [],
        "recent_vitals": {},
        "context_warnings": []
    }
    assert has_keys(obj, SCHEMA_KEYS_CONTEXT)

def test_evidence_schema():
    obj = {
        "evidence": [],
        "coverage": {},
        "limitations": []
    }
    assert has_keys(obj, SCHEMA_KEYS_EVIDENCE)

def test_explanation_schema():
    obj = {
        "differential": [],
        "urgency": "",
        "do_now": [],
        "what_to_track": [],
        "questions_for_doctor": [],
        "citations": [],
        "disclaimer": ""
    }
    assert has_keys(obj, SCHEMA_KEYS_EXPLANATION)

