#!/usr/bin/env python3
"""Build a enriched few-shot corpus from existing static fewshots + optional dataset samples.

Usage:
  python backend/scripts/build_fewshot_corpus.py \
    --symptom_src backend/fewshots_symptom.jsonl \
    --explanation_src backend/fewshots_explanation.jsonl \
    --out_symptom backend/fewshots_corpus_symptom.jsonl \
    --out_explanation backend/fewshots_corpus_explanation.jsonl \
    --tags chest_pain cardio neuro stroke abdominal infection derm psych general

Enrichment:
  - Adds tags inferred from keyword heuristics (e.g., 'chest', 'jaw' -> cardio/chest_pain; 'weakness','speech' -> neuro/stroke)
  - Copies raw_text from input JSON or constructs from text fields.

You can then set FEWSHOT_CORPUS_PATH_SYMPTOM/EXPLANATION to these outputs for dynamic retrieval.
"""
import argparse, json, os, re
from pathlib import Path

TAG_RULES = [
  (re.compile(r"\bchest pain|jaw radiation|exertional\b", re.I), ["cardio","chest_pain"]),
  (re.compile(r"\bunilateral weakness|slurred speech|facial droop\b", re.I), ["neuro","stroke"]),
  (re.compile(r"\babdominal pain|nausea|vomiting\b", re.I), ["abdominal"]),
  (re.compile(r"\brash|itching|dermatitis\b", re.I), ["derm"]),
  (re.compile(r"\bfatigue|malaise|fever\b", re.I), ["infection","general"]),
  (re.compile(r"\banxiety|depressed mood|sleep disturbance\b", re.I), ["psych"]),
]

KIND_INFER = {
  'symptom': 'symptom',
  'explanation': 'explanation'
}

def load_jsonl(path: str):
  items = []
  if not path or not os.path.exists(path):
    return items
  with open(path, 'r', encoding='utf-8') as f:
    for line in f:
      line = line.strip()
      if not line: continue
      try:
        j = json.loads(line)
        if isinstance(j, dict):
          items.append(j)
      except Exception:
        continue
  return items

def infer_tags(text: str):
  tags = set()
  for rx, lab in TAG_RULES:
    if rx.search(text):
      tags.update(lab)
  if not tags:
    tags.add('general')
  return sorted(tags)

def transform(kind: str, raw_item: dict):
  input_str = raw_item.get('input','')
  output_str = raw_item.get('output','')
  try:
    inp = json.loads(input_str)
  except Exception:
    inp = {}
  text_fields = []
  for k in ('text','symptoms'):  # fallback text sources
    v = inp.get(k)
    if isinstance(v,str):
      text_fields.append(v)
  raw_text = ' '.join(text_fields)[:400]
  tags = infer_tags(raw_text)
  return {
    'kind': kind,
    'input': input_str,
    'output': output_str,
    'tags': tags,
    'raw_text': raw_text
  }

def main():
  ap = argparse.ArgumentParser()
  ap.add_argument('--symptom_src', required=True)
  ap.add_argument('--explanation_src', required=True)
  ap.add_argument('--out_symptom', required=True)
  ap.add_argument('--out_explanation', required=True)
  ap.add_argument('--limit', type=int, default=200)
  args = ap.parse_args()

  sym_items = load_jsonl(args.symptom_src)
  exp_items = load_jsonl(args.explanation_src)

  out_sym = [transform('symptom', it) for it in sym_items[:args.limit]]
  out_exp = [transform('explanation', it) for it in exp_items[:args.limit]]

  Path(args.out_symptom).parent.mkdir(parents=True, exist_ok=True)
  Path(args.out_explanation).parent.mkdir(parents=True, exist_ok=True)

  with open(args.out_symptom,'w',encoding='utf-8') as f:
    for it in out_sym:
      f.write(json.dumps(it, ensure_ascii=False)+'\n')
  with open(args.out_explanation,'w',encoding='utf-8') as f:
    for it in out_exp:
      f.write(json.dumps(it, ensure_ascii=False)+'\n')

  print(f"Wrote {len(out_sym)} symptom corpus lines -> {args.out_symptom}")
  print(f"Wrote {len(out_exp)} explanation corpus lines -> {args.out_explanation}")

if __name__ == '__main__':
  main()

