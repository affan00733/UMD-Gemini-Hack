"""Dynamic few-shot retrieval for agents.
Builds an embedding + FAISS index over a corpus of tagged few-shot examples
allowing selection of most relevant exemplars per user query/primary symptom.

Each JSONL line should contain at minimum:
  {"kind": "symptom"|"explanation", "input": "<JSON string>", "output": "<JSON string>", "tags": ["chest_pain","neuro","abdomen"], "raw_text": "Chest pain with exertion"}

Environment variables:
  FEWSHOT_CORPUS_PATH_SYMPTOM
  FEWSHOT_CORPUS_PATH_EXPLANATION
  FEWSHOT_DYNAMIC_ENABLED ("true" to enable retrieval)
  FEWSHOT_MAX_RETRIEVED (default: 5)

Optional persistence:
  FEWSHOT_INDEX_CACHE_DIR: if set, store <kind>_index.faiss and <kind>_docs.jsonl for faster restarts.
"""
from __future__ import annotations
from typing import List, Dict, Any, Optional
import os, json, threading
import numpy as np
from sentence_transformers import SentenceTransformer
try:
    import faiss  # type: ignore
except Exception:
    faiss = None
import pathlib

_LOCK = threading.Lock()
_model: Optional[SentenceTransformer] = None
_indexes: Dict[str, Any] = {}  # kind -> (faiss_index, docs)

DEFAULT_MODEL_NAME = os.getenv("EMBED_MODEL", "sentence-transformers/all-MiniLM-L6-v2")

CACHE_DIR = os.getenv("FEWSHOT_INDEX_CACHE_DIR")

def _get_model():
    global _model
    if _model is None:
        _model = SentenceTransformer(DEFAULT_MODEL_NAME)
    return _model

def _encode(texts: List[str]) -> np.ndarray:
    embs = _get_model().encode(texts, convert_to_numpy=True, normalize_embeddings=True)
    return embs.astype(np.float32)

def _load_jsonl(path: str) -> List[Dict[str, Any]]:
    out = []
    if not path or not os.path.exists(path):
        return out
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line: continue
            try:
                j = json.loads(line)
                if isinstance(j, dict) and j.get("input") and j.get("output"):
                    out.append(j)
            except Exception:
                continue
    return out

def _build_index(kind: str, path: str):
    if not faiss:
        return
    docs = _load_jsonl(path)
    if not docs:
        return
    texts = []
    for d in docs:
        raw_text = d.get("raw_text")
        if not raw_text:
            # attempt derive text from input JSON
            try:
                inp = json.loads(d.get("input", "{}"))
                raw_text = inp.get("text") or inp.get("symptoms") or ""
            except Exception:
                raw_text = ""
        tags = " ".join(d.get("tags") or [])
        combined = (raw_text or "") + " " + tags
        texts.append(combined.strip())
    if not texts:
        return
    embs = _encode(texts)
    assert isinstance(embs, np.ndarray)
    index = faiss.IndexFlatIP(embs.shape[1])
    index.add(embs)
    _indexes[kind] = (index, docs)
    _persist(kind, index, docs)

def ensure_indexes():
    if os.getenv("FEWSHOT_DYNAMIC_ENABLED", "true").lower() not in ("true","1","yes"):
        return
    with _LOCK:
        if _indexes:  # already built
            return
        paths = {
            "symptom": os.getenv("FEWSHOT_CORPUS_PATH_SYMPTOM"),
            "explanation": os.getenv("FEWSHOT_CORPUS_PATH_EXPLANATION"),
        }
        DISABLE_CACHE = os.getenv("FEWSHOT_DISABLE_CACHE", "false").lower() in ("true","1","yes")
        for kind, p in paths.items():
            if not DISABLE_CACHE:
                if kind not in _indexes and _try_load_cached(kind):
                    continue
            if p:
                _build_index(kind, p)

def retrieve_examples(kind: str, query: str, top_k: int | None = None) -> Optional[List[Dict[str, str]]]:
    ensure_indexes()
    if kind not in _indexes or not faiss:
        return None
    index, docs = _indexes[kind]
    if not docs:
        return None
    top_k = top_k or int(os.getenv("FEWSHOT_MAX_RETRIEVED", "5"))
    include_tags = os.getenv("FEWSHOT_INCLUDE_TAGS", "false").lower() in ("true","1","yes")
    q_vec = _encode([query])
    D, I = index.search(q_vec, min(top_k, len(docs)))
    out: List[Dict[str, str]] = []
    for idx in I[0]:
        i = int(idx)
        if i < 0 or i >= len(docs):
            continue
        d = docs[i]
        item = {"input": d.get("input", ""), "output": d.get("output", "")}
        if include_tags:
            item["tags"] = d.get("tags", [])
        out.append(item)
    return out or None

def build_query_from_user_text(user_text: str, extra_terms: Optional[List[str]] = None) -> str:
    parts = [user_text]
    if extra_terms:
        parts.extend([t for t in extra_terms if t])
    return " ".join(parts)[:512]

def _cache_paths(kind: str) -> tuple[pathlib.Path, pathlib.Path]:
    assert CACHE_DIR
    d = pathlib.Path(CACHE_DIR)
    return d / f"{kind}_index.faiss", d / f"{kind}_docs.jsonl"

def _try_load_cached(kind: str):
    if not CACHE_DIR or not faiss:
        return False
    index_path, docs_path = _cache_paths(kind)
    if not index_path.exists() or not docs_path.exists():
        return False
    try:
        idx = faiss.read_index(str(index_path))
        # read docs
        docs = []
        with open(docs_path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    docs.append(json.loads(line))
                except Exception:
                    continue
        if docs:
            _indexes[kind] = (idx, docs)
            return True
    except Exception:
        return False
    return False

def _persist(kind: str, index, docs: List[Dict[str, Any]]):
    if not CACHE_DIR or not faiss:
        return
    try:
        p = pathlib.Path(CACHE_DIR)
        p.mkdir(parents=True, exist_ok=True)
        index_path, docs_path = _cache_paths(kind)
        faiss.write_index(index, str(index_path))
        with open(docs_path, "w", encoding="utf-8") as f:
            for d in docs:
                f.write(json.dumps(d, ensure_ascii=False) + "\n")
    except Exception:
        pass

# Convenience wrappers used by agents

def get_symptom_fewshots(user_text: str) -> Optional[List[Dict[str, str]]]:
    return retrieve_examples("symptom", build_query_from_user_text(user_text))

def get_explanation_fewshots(symptoms: Dict[str, Any]) -> Optional[List[Dict[str, str]]]:
    names = []
    for s in (symptoms.get("normalized_symptoms") or []):
        names.append(s.get("name"))
        for m in (s.get("modifiers") or []):
            if isinstance(m, str):
                names.append(m)
    query = build_query_from_user_text(" ".join([n for n in names if n]))
    return retrieve_examples("explanation", query)

def reset_indexes():
    global _indexes
    with _LOCK:
        _indexes = {}
