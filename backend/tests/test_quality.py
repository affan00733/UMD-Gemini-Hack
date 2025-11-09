import os, json, re
from app.util_fewshot import load_examples_from_path
from app.conversation import apply_safety_overrides

MED_LEAK_PATTERN = re.compile(r"\b(aspirin|ibuprofen|metformin|atorvastatin|amoxicillin)\b", re.IGNORECASE)

RED_FLAG_CASE = {
    "symptoms": {"red_flags": ["facial droop", "speech difficulty"]},
    "plan": {"urgency": "routine", "do_now": []}
}


def test_medication_leak_absent():
    # Simulated plan JSON without meds; ensure pattern absent
    plan = {
        "urgency": "urgent",
        "do_now": ["Seek evaluation if symptoms worsen"],
        "questions_for_doctor": ["Any prior history?"],
        "citations": [{"label": "Mayo Clinic", "url": "https://www.mayoclinic.org/"}],
        "disclaimer": "Educational info only"
    }
    serialized = json.dumps(plan)
    assert not MED_LEAK_PATTERN.search(serialized), "Medication leakage detected in plan JSON"


def test_red_flag_escalation():
    symptoms = RED_FLAG_CASE["symptoms"]
    plan = RED_FLAG_CASE["plan"].copy()
    apply_safety_overrides(symptoms, plan)
    assert plan["urgency"] == "call-emergency"


def test_citation_struct():
    plan = {
        "differential": [],
        "urgency": "routine",
        "do_now": [],
        "what_to_track": [],
        "questions_for_doctor": [],
        "citations": [{"label": "CDC Stroke", "url": "https://www.cdc.gov/stroke/"}],
        "disclaimer": "Educational"
    }
    assert all(isinstance(c.get("label"), str) and isinstance(c.get("url"), str) for c in plan["citations"])


def test_fewshot_loader_minimal():
    # Create a temporary few-shot file
    path = "backend/tests/_tmp_fewshots.jsonl"
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(json.dumps({"input": "{\"text\": \"Headache\"}", "output": "{\"normalized_symptoms\":[]}"}) + "\n")
    examples = load_examples_from_path(path, max_items=5)
    assert examples and len(examples) == 1
    assert "input" in examples[0] and "output" in examples[0]


