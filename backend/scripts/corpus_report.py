#!/usr/bin/env python3
"""Print tag coverage and counts for a few-shot corpus JSONL.

Usage:
  python backend/scripts/corpus_report.py --path backend/fewshots_corpus_symptom.jsonl

Output:
  - total lines
  - counts per tag (descending)
"""
import argparse, json, os
from collections import Counter

def load(path: str):
  items = []
  if not os.path.exists(path):
    return items
  with open(path,'r',encoding='utf-8') as f:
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

def main():
  ap = argparse.ArgumentParser()
  ap.add_argument('--path', required=True)
  args = ap.parse_args()
  items = load(args.path)
  total = len(items)
  c = Counter()
  for it in items:
    for t in it.get('tags') or []:
      c[t] += 1
  print(f"Total lines: {total}")
  for tag, n in c.most_common():
    print(f"{tag}: {n}")

if __name__ == '__main__':
  main()

