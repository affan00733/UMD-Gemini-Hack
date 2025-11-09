#!/usr/bin/env python3
"""Convert HF medical datasets (UCSD medical_dialog, EPFL guidelines) into enriched few-shot corpus JSONL.

Each output line:
  {"kind": "symptom"|"explanation", "input": "<JSON>", "output": "<JSON>", "tags": [...], "raw_text": "..."}

Heuristics:
  - For symptom examples, take an early user-facing sentence as 'text'
  - For explanation examples, fabricate minimal structured plan shells (no treatment, dosing)
  - Tag domains using keyword rules (neuro, cardio, abdominal, derm, infection, psych, general)

Usage:
  python backend/scripts/convert_datasets_to_corpus.py \
    --out_symptom backend/fewshots_corpus_symptom.jsonl \
    --out_explanation backend/fewshots_corpus_explanation.jsonl \
    --limit 200

Environment (optional): set HF_DATASETS_OFFLINE=1 to skip remote downloads.
Falls back to existing static few-shots if datasets unavailable.
"""
import os, json, argparse, re
from pathlib import Path

TAG_RULES = [
  (re.compile(r"\bchest pain|jaw radiation|exertional\b", re.I), ["cardio","chest_pain"]),
  (re.compile(r"\bunilateral weakness|slurred speech|facial droop|aphasia\b", re.I), ["neuro","stroke"]),
  (re.compile(r"\babdominal pain|nausea|vomiting|diarrhea\b", re.I), ["abdominal"]),
  (re.compile(r"\brash|itching|dermatitis|hives\b", re.I), ["derm"]),
  (re.compile(r"\bfever|chills|fatigue|malaise\b", re.I), ["infection","general"]),
  (re.compile(r"\banxiety|depressed mood|suicidal|panic\b", re.I), ["psych"]),
]

def infer_tags(text: str):
  tags = set()
  for rx, labs in TAG_RULES:
    if rx.search(text):
      tags.update(labs)
  if not tags:
    tags.add("general")
  return sorted(tags)

try:
  from datasets import load_dataset  # type: ignore
except Exception:
  load_dataset = None

def safe_load(name: str, trust: bool = True):
  if not load_dataset:
    return None
  try:
    return load_dataset(name, trust_remote_code=trust)
  except Exception:
    return None

def build_symptom_examples(limit: int):
  ds = safe_load("UCSD26/medical_dialog")
  if not ds:
    return []
  split = ds.get("train") or next(iter(ds.values()))
  out = []
  for row in split.shuffle(seed=17):
    text = None
    for k in ("dialogue","symptom","utterance","conversation"):
      v = row.get(k)
      if isinstance(v, str) and len(v) > 20:
        text = v
        break
    if not text:
      continue
    first = text.split(".")[0][:280].strip()
    tags = infer_tags(first)
    input_json = {"text": first, "locale": "en"}
    output_json = {
      "normalized_symptoms": [],
      "red_flags": [],
      "vitals_requested": [],
      "initial_triage_level": "routine",
      "followup_questions": ["Can you clarify duration?"],
      "assumptions": []
    }
    out.append({"kind":"symptom","input": json.dumps(input_json, ensure_ascii=False),"output": json.dumps(output_json, ensure_ascii=False),"tags": tags,"raw_text": first})
    if len(out) >= limit:
      break
  return out

def build_explanation_examples(limit: int):
  ds = safe_load("epfl-llm/guidelines")
  if not ds:
    return []
  split = ds.get("train") or next(iter(ds.values()))
  out = []
  for row in split.shuffle(seed=29):
    title = row.get("title") or row.get("name") or "Guideline"
    snippet = row.get("text") or ""
    text = f"{title} {snippet}"[:400]
    tags = infer_tags(text)
    input_json = {"symptoms": {}, "context": {}, "evidence": {"evidence":[{"source":"Guideline","id": title[:50],"title": title,"snippet": snippet[:160],"url": row.get("url") or "https://example.org"}]}}
    output_json = {
      "differential": [],
      "urgency": "routine",
      "do_now": ["Monitor symptoms"],
      "what_to_track": ["symptom frequency"],
      "questions_for_doctor": ["Any prior episodes?"],
      "citations": [{"label": title[:80], "url": row.get("url") or "https://example.org"}],
      "disclaimer": "Educational only"
    }
    out.append({"kind":"explanation","input": json.dumps(input_json, ensure_ascii=False),"output": json.dumps(output_json, ensure_ascii=False),"tags": tags,"raw_text": text})
    if len(out) >= limit:
      break
  return out

def main():
  ap = argparse.ArgumentParser()
  ap.add_argument("--out_symptom", required=True)
  ap.add_argument("--out_explanation", required=True)
  ap.add_argument("--limit", type=int, default=200)
  args = ap.parse_args()

  symptoms = build_symptom_examples(args.limit)
  explanations = build_explanation_examples(args.limit)

  # Fallback minimal examples if datasets not available
  if not symptoms:
    symptoms = [{"kind":"symptom","input": json.dumps({"text":"Severe exertional chest pain radiating to jaw","locale":"en"}),"output": json.dumps({"normalized_symptoms":[],"red_flags":[],"vitals_requested":[],"initial_triage_level":"urgent","followup_questions":["When did it start?"],"assumptions":[]}),"tags":["cardio","chest_pain"],"raw_text":"Severe exertional chest pain radiating to jaw"}]
  if not explanations:
    explanations = [{"kind":"explanation","input": json.dumps({"symptoms":{},"context":{},"evidence":{}}),"output": json.dumps({"differential":[],"urgency":"routine","do_now":[],"what_to_track":[],"questions_for_doctor":[],"citations":[],"disclaimer":"Educational"}),"tags":["general"],"raw_text":"Generic guidance"}]

  Path(args.out_symptom).parent.mkdir(parents=True, exist_ok=True)
  Path(args.out_explanation).parent.mkdir(parents=True, exist_ok=True)
  with open(args.out_symptom,"w",encoding="utf-8") as f:
    for ex in symptoms:
      f.write(json.dumps(ex, ensure_ascii=False) + "\n")
  with open(args.out_explanation,"w",encoding="utf-8") as f:
    for ex in explanations:
      f.write(json.dumps(ex, ensure_ascii=False) + "\n")
  print(f"Wrote {len(symptoms)} symptom examples -> {args.out_symptom}")
  print(f"Wrote {len(explanations)} explanation examples -> {args.out_explanation}")

if __name__ == "__main__":
  main()

