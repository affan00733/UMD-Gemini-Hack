#!/usr/bin/env python3
"""
Prepare few-shot examples from external datasets into a simple JSON lines format
with objects {"input": <string>, "output": <string>} for each agent.
This script does not download datasets; it expects preprocessed snippets.
You can adapt it to parse the referenced datasets if needed.
"""
import json, argparse, sys, os

TEMPLATE = {
  "symptom": {
    "input": {"text": "Severe exertional chest pain radiating to jaw", "locale": "en"},
    "output": {
      "normalized_symptoms": [{"name":"chest pain","snomed":"29857009","onset":None,"severity":"severe","laterality":None,"modifiers":["exertional","radiation to jaw"]}],
      "red_flags": ["exertional chest pain","radiation to jaw"],
      "vitals_requested": ["heart_rate","bp","temperature"],
      "initial_triage_level": "urgent",
      "followup_questions": ["When did this start?"],
      "assumptions": ["No known CAD unless provided"]
    }
  },
  "explanation": {
    "input": {"symptoms": {}, "context": {}, "evidence": {}},
    "output": {
      "differential": [{"condition":"stable angina","likelihood":"moderate","rationale":["exertional chest pain"],"red_flags_hit":["exertional chest pain"],"next_steps":["see clinician within 24-48h"]}],
      "urgency":"urgent",
      "do_now":["If chest pain worsens, call emergency"],
      "what_to_track":["pain severity"],
      "questions_for_doctor":["Any prior cardiac history?"],
      "citations":[{"label":"Mayo Clinic","url":"https://www.mayoclinic.org/"}],
      "disclaimer":"Educational info, not a diagnosis."
    }
  }
}


def main():
  ap = argparse.ArgumentParser()
  ap.add_argument("--kind", choices=["symptom","explanation"], required=True)
  ap.add_argument("--out", required=True)
  args = ap.parse_args()
  ex = TEMPLATE[args.kind]
  inp = json.dumps(ex["input"], ensure_ascii=False)
  outp = json.dumps(ex["output"], ensure_ascii=False)
  # Ensure parent directory exists
  out_dir = os.path.dirname(args.out)
  if out_dir:
    os.makedirs(out_dir, exist_ok=True)
  with open(args.out, "w", encoding="utf-8") as f:
    f.write(json.dumps({"input": inp, "output": outp}, ensure_ascii=False) + "\n")
  print("wrote", args.out)

if __name__ == "__main__":
  sys.exit(main())
