#!/usr/bin/env python3
"""Seed a multi-domain symptom few-shot corpus for dynamic retrieval.
Writes a JSONL file where each line has: {kind,input,output,tags,raw_text}.
Usage:
  python backend/scripts/seed_symptom_corpus.py \
    --out backend/fewshots_corpus_symptom.jsonl \
    --per_tag 5
"""
import argparse, json, random
from pathlib import Path

SEEDS = {
  "cardio": [
    "Severe exertional chest pain radiating to jaw",
    "Chest tightness with shortness of breath during exercise",
    "Pressure-like chest pain started 30 minutes ago",
    "Palpitations with lightheadedness",
    "Chest discomfort worse on exertion"
  ],
  "neuro": [
    "Sudden unilateral weakness and slurred speech",
    "Severe headache with neck stiffness",
    "New onset seizures",
    "Double vision and unsteady gait",
    "Sudden facial droop with arm weakness"
  ],
  "abdominal": [
    "Severe right lower quadrant abdominal pain with fever",
    "Nausea vomiting and abdominal cramps",
    "Lower abdominal pain worse after meals",
    "Bloody diarrhea with abdominal pain",
    "Upper abdominal pain radiating to back"
  ],
  "derm": [
    "Itchy red rash on arms",
    "Painful blistering skin lesions",
    "Scaly rash on scalp",
    "Hives after eating peanuts",
    "Rash with fever"
  ],
  "infection": [
    "High fever and productive cough",
    "Sore throat with swollen glands",
    "Burning urination and frequency",
    "Fever chills and muscle aches",
    "Persistent cough with low-grade fever"
  ],
  "psych": [
    "Panic attacks with chest tightness",
    "Persistent low mood and poor sleep",
    "Racing thoughts and poor concentration",
    "Severe anxiety in crowds",
    "Anhedonia and fatigue"
  ],
  "general": [
    "Fatigue for two weeks and low energy",
    "Dizziness on standing",
    "Unintentional weight loss",
    "Night sweats and fatigue",
    "Loss of appetite"
  ],
}

DEFAULT_OUTPUT = {
  "normalized_symptoms": [],
  "red_flags": [],
  "vitals_requested": [],
  "initial_triage_level": "routine",
  "followup_questions": ["When did it start?"],
  "assumptions": []
}

def make_line(text: str, tags):
  return {
    "kind": "symptom",
    "input": json.dumps({"text": text, "locale": "en"}, ensure_ascii=False),
    "output": json.dumps(DEFAULT_OUTPUT, ensure_ascii=False),
    "tags": tags,
    "raw_text": text
  }

def main():
  ap = argparse.ArgumentParser()
  ap.add_argument('--out', required=True)
  ap.add_argument('--per_tag', type=int, default=5)
  args = ap.parse_args()

  lines = []
  for tag, texts in SEEDS.items():
    picks = texts[:args.per_tag]
    for t in picks:
      tags = [tag]
      if tag == 'cardio' and 'chest' in t.lower():
        tags.append('chest_pain')
      if tag == 'neuro' and ('weakness' in t.lower() or 'speech' in t.lower()):
        tags.append('stroke')
      lines.append(make_line(t, tags))

  Path(args.out).parent.mkdir(parents=True, exist_ok=True)
  with open(args.out, 'w', encoding='utf-8') as f:
    for l in lines:
      f.write(json.dumps(l, ensure_ascii=False) + '\n')
  print(f"Wrote {len(lines)} symptom examples -> {args.out}")

if __name__ == '__main__':
  main()

