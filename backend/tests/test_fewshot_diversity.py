import os, json, tempfile
from app.fewshot_retrieval import ensure_indexes, retrieve_examples, reset_indexes

def _write_lines(path, lines):
    with open(path,'w',encoding='utf-8') as f:
        for l in lines:
            f.write(json.dumps(l) + '\n')

def test_cardio_vs_neuro_retrieval_is_distinct():
    fd, path = tempfile.mkstemp(prefix='fewshot_corpus_', suffix='.jsonl')
    os.close(fd)
    lines = [
        {"kind":"symptom","input": json.dumps({"text":"Severe exertional chest pain radiating to jaw","locale":"en"}),
         "output": "{}", "tags":["cardio","chest_pain"], "raw_text":"severe exertional chest pain radiating jaw"},
        {"kind":"symptom","input": json.dumps({"text":"Sudden unilateral weakness and slurred speech","locale":"en"}),
         "output": "{}", "tags":["neuro","stroke"], "raw_text":"sudden unilateral weakness slurred speech"},
    ]
    _write_lines(path, lines)
    os.environ['FEWSHOT_DYNAMIC_ENABLED'] = 'true'
    os.environ['FEWSHOT_CORPUS_PATH_SYMPTOM'] = path
    os.environ['FEWSHOT_INCLUDE_TAGS'] = 'true'
    os.environ['FEWSHOT_DISABLE_CACHE'] = 'true'

    reset_indexes()
    ensure_indexes()

    cardio = retrieve_examples('symptom', 'exertional chest pain radiating jaw', top_k=1)
    neuro = retrieve_examples('symptom', 'unilateral weakness slurred speech', top_k=1)

    assert cardio and neuro
    assert cardio[0].get('tags') != neuro[0].get('tags')

    try:
        os.remove(path)
    except OSError:
        pass
