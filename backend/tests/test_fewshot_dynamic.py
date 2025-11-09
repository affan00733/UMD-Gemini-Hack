import os, json, tempfile
from app.fewshot_retrieval import ensure_indexes, retrieve_examples

def test_dynamic_fewshot_disabled_by_default():
    # If no corpus path is defined retrieval returns None (acceptable) or empty list
    os.environ.pop('FEWSHOT_CORPUS_PATH_SYMPTOM', None)
    os.environ.pop('FEWSHOT_CORPUS_PATH_EXPLANATION', None)
    os.environ['FEWSHOT_DYNAMIC_ENABLED'] = 'true'
    ensure_indexes()
    ex = retrieve_examples('symptom', 'headache', top_k=3)
    assert ex is None or isinstance(ex, list)

def test_dynamic_fewshot_with_corpus():
    # Build a tiny temporary corpus with two symptom examples
    fd, path = tempfile.mkstemp(prefix='fewshot_symptom_', suffix='.jsonl')
    os.close(fd)
    lines = [
        {
            "kind": "symptom",
            "input": json.dumps({"text": "Severe exertional chest pain radiating to jaw", "locale": "en"}),
            "output": json.dumps({"normalized_symptoms": [], "red_flags": [], "vitals_requested": [], "initial_triage_level": "urgent", "followup_questions": ["When did it start?"], "assumptions": []}),
            "tags": ["cardio","chest_pain"],
            "raw_text": "severe exertional chest pain radiating jaw"
        },
        {
            "kind": "symptom",
            "input": json.dumps({"text": "Sudden unilateral weakness and slurred speech", "locale": "en"}),
            "output": json.dumps({"normalized_symptoms": [], "red_flags": [], "vitals_requested": [], "initial_triage_level": "urgent", "followup_questions": ["When did weakness start?"], "assumptions": []}),
            "tags": ["neuro","stroke"],
            "raw_text": "sudden unilateral weakness slurred speech"
        },
    ]
    with open(path, 'w', encoding='utf-8') as f:
        for l in lines:
            f.write(json.dumps(l) + '\n')
    os.environ['FEWSHOT_CORPUS_PATH_SYMPTOM'] = path
    os.environ['FEWSHOT_DYNAMIC_ENABLED'] = 'true'
    # Force (re)build indexes
    ensure_indexes()
    results = retrieve_examples('symptom', 'exertional chest pain', top_k=2)
    assert results is not None and len(results) >= 1
    # Clean up temp file
    try:
        os.remove(path)
    except OSError:
        pass
