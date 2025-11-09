from typing import List, Dict, Any
import os
import json
import numpy as np
from sentence_transformers import SentenceTransformer

# Require FAISS; if missing, raise with guidance.
try:
    import faiss  # type: ignore
except ModuleNotFoundError as e:
    raise RuntimeError("FAISS not installed. Install with: pip install faiss-cpu==1.12.0 (or appropriate platform build) in the ACTIVE virtual environment before starting the server.") from e

_model = None
_index = None  # FAISS index
_docs: List[Dict[str, Any]] = []
_doc_ids = set()

_CACHE_DIR = os.getenv("RAG_INDEX_CACHE_DIR")
_INDEX_PATH = os.path.join(_CACHE_DIR, "rag_index.faiss") if _CACHE_DIR else None
_DOCS_PATH = os.path.join(_CACHE_DIR, "rag_docs.jsonl") if _CACHE_DIR else None


def _get_model():
    global _model
    if _model is None:
        name = os.getenv("EMBED_MODEL", "sentence-transformers/all-MiniLM-L6-v2")
        _model = SentenceTransformer(name)
    return _model


def _encode(texts: List[str]) -> np.ndarray:
    embs = _get_model().encode(texts, convert_to_numpy=True, normalize_embeddings=True)
    return embs.astype(np.float32)


def _make_text(d: Dict[str, Any]) -> str:
    return (d.get("title", "") + "\n" + d.get("snippet", "")).strip()


def _persist_if_enabled():
    if not _CACHE_DIR:
        return
    os.makedirs(_CACHE_DIR, exist_ok=True)
    if _INDEX_PATH:
        faiss.write_index(_index, _INDEX_PATH)
    if _DOCS_PATH:
        with open(_DOCS_PATH, "w", encoding="utf-8") as f:
            for d in _docs:
                f.write(json.dumps(d, ensure_ascii=False) + "\n")


def _load_if_enabled() -> bool:
    global _index, _docs, _doc_ids
    if not _CACHE_DIR or not _INDEX_PATH or not _DOCS_PATH:
        return False
    if not (os.path.exists(_INDEX_PATH) and os.path.exists(_DOCS_PATH)):
        return False
    try:
        idx = faiss.read_index(_INDEX_PATH)
        docs: List[Dict[str, Any]] = []
        with open(_DOCS_PATH, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    docs.append(json.loads(line))
                except Exception:
                    continue
        if docs:
            _index = idx
            _docs = docs
            _doc_ids = { (d.get("url") or d.get("id") or d.get("title")) for d in docs if (d.get("url") or d.get("id") or d.get("title")) }
            return True
    except Exception:
        return False
    return False


def build_index(docs: List[Dict[str, Any]]):
    global _index, _docs, _doc_ids
    _docs = []
    _doc_ids = set()
    texts = []
    for d in docs:
        uid = d.get("url") or d.get("id") or d.get("title")
        if not uid or uid in _doc_ids:
            continue
        _doc_ids.add(uid)
        _docs.append(d)
        texts.append(_make_text(d))
    if not texts:
        _index = None
        return
    vecs = _encode(texts)
    dim = vecs.shape[1]
    _index = faiss.IndexFlatIP(dim)
    assert _index is not None
    _index.add(vecs)
    _persist_if_enabled()


def append_to_index(docs: List[Dict[str, Any]]):
    global _index, _docs, _doc_ids
    add_texts = []
    for d in docs:
        uid = d.get("url") or d.get("id") or d.get("title")
        if not uid or uid in _doc_ids:
            continue
        _doc_ids.add(uid)
        _docs.append(d)
        add_texts.append(_make_text(d))
    if not add_texts:
        return
    vecs = _encode(add_texts)
    if _index is None:
        dim = vecs.shape[1]
        _index = faiss.IndexFlatIP(dim)
    assert _index is not None
    _index.add(vecs)
    _persist_if_enabled()


def ensure_index():
    # Load from cache if present, else no-op (index builds occur via build/append)
    if _index is None:
        _load_if_enabled()


def query_index(text: str, top_k: int = 3) -> List[Dict[str, Any]]:
    global _index, _docs
    ensure_index()
    if _index is None or not _docs:
        return []
    assert _index is not None
    q = _encode([text])
    D, I = _index.search(q, top_k)
    out: List[Dict[str, Any]] = []
    for idx in I[0]:
        i = int(idx)
        if 0 <= i < len(_docs):
            out.append(_docs[i])
    return out
