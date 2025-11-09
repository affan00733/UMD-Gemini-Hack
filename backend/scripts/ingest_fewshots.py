#!/usr/bin/env python3
"""
Ingest external HF datasets (UCSD medical_dialog, EPFL guidelines) into few-shot JSONL files
compatible with util_fewshot.load_examples_from_path.

Each line: {"input": <JSON string>, "output": <JSON string>}
We create symptom few-shots (normalize intake) and explanation few-shots (build differential/plan)
by sampling and lightly transforming dataset examples.

Usage:
  python backend/scripts/ingest_fewshots.py \
    --symptom_out backend/fewshots_symptom.jsonl \
    --explanation_out backend/fewshots_explanation.jsonl \
    --max 20

If the HF datasets are not available or fail, script will keep existing files or create minimal seed examples.
"""
import os, json, argparse, random, sys
from pathlib import Path

try:
    from datasets import load_dataset
except Exception:
    load_dataset = None

MIN_SYMPTOM = {
    "input": {"text": "Severe exertional chest pain radiating to jaw", "locale": "en"},
    "output": {
        "normalized_symptoms": [{"name":"chest pain","snomed":"29857009","onset":None,"severity":"severe","laterality":None,"modifiers":["exertional","jaw radiation"]}],
        "red_flags": ["exertional chest pain","jaw radiation"],
        "vitals_requested": ["heart_rate","bp","temperature"],
        "initial_triage_level": "urgent",
        "followup_questions": ["When did it start?"],
        "assumptions": ["No prior CAD disclosed"]
    }
}

MIN_EXPLANATION = {
    "input": {"symptoms": {}, "context": {}, "evidence": {}},
    "output": {
        "differential": [{"condition":"stable angina","likelihood":"moderate","rationale":"exertional chest pain","red_flags_hit":["exertional chest pain"],"next_steps":["clinical evaluation within 24h"]}],
        "urgency":"urgent",
        "do_now":["Rest; seek evaluation if worsening"],
        "what_to_track":["pain severity"],
        "questions_for_doctor":["Any prior cardiac testing?"],
        "citations":[{"label":"Mayo Clinic—Chest pain","url":"https://www.mayoclinic.org/symptoms/chest-pain"}],
        "disclaimer":"Educational; not a diagnosis."
    }
}

def serialize_line(obj):
    return json.dumps({"input": json.dumps(obj["input"], ensure_ascii=False), "output": json.dumps(obj["output"], ensure_ascii=False)}, ensure_ascii=False)

def build_from_medical_dialog(max_items: int):
    if not load_dataset:
        return []
    try:
        ds = load_dataset("UCSD26/medical_dialog")
    except Exception:
        return []
    samples = []
    # dataset structure may have multiple splits; pick 'train' if exists
    split = ds.get("train") or next(iter(ds.values()))
    for row in split.shuffle(seed=42).select(range(min(len(split), max_items*2))):
        # row may have fields like 'dialogue' or 'symptom' depending on dataset schema
        text = None
        for k in ("dialogue","symptom","utterance","conversation"):
            if k in row and isinstance(row[k], str):
                text = row[k]
                break
        if not text:
            continue
        # Basic heuristic: first sentence as symptom input
        symptom_input = text.split(".")[0][:300]
        ex = {
            "input": {"text": symptom_input, "locale": "en"},
            "output": {
                "normalized_symptoms": [],
                "red_flags": [],
                "vitals_requested": [],
                "initial_triage_level": "routine",
                "followup_questions": ["Can you clarify duration?"],
                "assumptions": []
            }
        }
        samples.append(ex)
        if len(samples) >= max_items:
            break
    return samples

def build_explanation_from_guidelines(max_items: int):
    if not load_dataset:
        return []
    try:
        ds = load_dataset("epfl-llm/guidelines")
    except Exception:
        return []
    samples = []
    split = ds.get("train") or next(iter(ds.values()))
    for row in split.shuffle(seed=7).select(range(min(len(split), max_items*2))):
        title = row.get("title") or row.get("name") or "Guideline"
        url = row.get("url") or "https://example.org/guideline"
        ex = {
            "input": {"symptoms": {}, "context": {}, "evidence": {"evidence": [{"source":"Guideline","id": title[:50], "title": title, "snippet": "", "url": url}] }},
            "output": {
                "differential": [],
                "urgency": "routine",
                "do_now": ["Monitor symptoms"],
                "what_to_track": ["symptom frequency"],
                "questions_for_doctor": ["Any prior episodes?"],
                "citations": [{"label": title[:80], "url": url}],
                "disclaimer": "Educational only"
            }
        }
        samples.append(ex)
        if len(samples) >= max_items:
            break
    return samples

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--symptom_out", required=True)
    ap.add_argument("--explanation_out", required=True)
    ap.add_argument("--max", type=int, default=20)
    args = ap.parse_args()

    symptom_examples = build_from_medical_dialog(args.max)
    explanation_examples = build_explanation_from_guidelines(args.max)

    if not symptom_examples:
        symptom_examples = [MIN_SYMPTOM]
    if not explanation_examples:
        explanation_examples = [MIN_EXPLANATION]

    Path(args.symptom_out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.explanation_out).parent.mkdir(parents=True, exist_ok=True)

    with open(args.symptom_out, "w", encoding="utf-8") as f:
        for ex in symptom_examples:
            f.write(serialize_line(ex) + "\n")
    with open(args.explanation_out, "w", encoding="utf-8") as f:
        for ex in explanation_examples:
            f.write(serialize_line(ex) + "\n")
    print(f"Wrote {len(symptom_examples)} symptom few-shots → {args.symptom_out}")
    print(f"Wrote {len(explanation_examples)} explanation few-shots → {args.explanation_out}")

if __name__ == "__main__":
    sys.exit(main())

