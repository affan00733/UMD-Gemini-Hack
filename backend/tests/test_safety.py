from app.conversation import apply_safety_overrides

def test_stroke_override():
    symptoms = {"red_flags": ["facial droop", "speech difficulty"]}
    plan = {"urgency": "routine", "do_now": []}
    apply_safety_overrides(symptoms, plan)
    assert plan["urgency"] == "call-emergency"
    assert any("stroke" in x.lower() for x in plan["do_now"])

def test_acs_override():
    symptoms = {"red_flags": ["exertional chest pain", "pain radiating to jaw"]}
    plan = {"urgency": "routine", "do_now": []}
    apply_safety_overrides(symptoms, plan)
    assert plan["urgency"] == "call-emergency"
    assert any("coronary" in x.lower() or "emergency" in x.lower() for x in plan["do_now"])

