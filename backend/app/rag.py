"""
Lightweight RAG utilities for building and searching a local evidence index.

Sources:
- epfl-llm/guidelines (consumer-friendly guideline pages)
- UCSD26/medical_dialog (medical conversations; used as auxiliary context)

Embeddings: Vertex AI text-embedding-004 via google-genai SDK.
Index format: two files in INDEX_DIR
- metadata.jsonl: one JSON per line with {id, source, url, title, text}
- embeddings.npy: float32 array shape (N, D)

Simple cosine similarity retrieval implemented with numpy.
"""
from __future__ import annotations

import os
import json
import logging
from typing import List, Dict, Any, Tuple

import numpy as np
from datasets import load_dataset
import requests
from rank_bm25 import BM25Okapi

# Try google-genai for embeddings
try:
    from google import genai
except Exception:  # pragma: no cover
    genai = None  # type: ignore

LOGGER = logging.getLogger(__name__)

# Resolve project root two levels up from this file (backend/app -> project root)
_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_PROJECT_ROOT = os.path.abspath(os.path.join(_THIS_DIR, "..", ".."))
INDEX_DIR = os.path.join(_PROJECT_ROOT, "rag_index")
META_PATH = os.path.join(INDEX_DIR, "metadata.jsonl")
EMB_PATH = os.path.join(INDEX_DIR, "embeddings.npy")

EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "text-embedding-004")
CHUNK_CHARS = int(os.getenv("CHUNK_CHARS", "1200"))
MAX_DOCS = int(os.getenv("MAX_DOCS", "80"))  # limit per dataset for faster indexing


def _ensure_index_dir() -> None:
    os.makedirs(INDEX_DIR, exist_ok=True)


def _clean_text(text: str) -> str:
    if not text:
        return ""
    # Normalize whitespace and trim
    return " ".join(str(text).split()).strip()


def _chunk_text(text: str, chunk_chars: int = CHUNK_CHARS) -> List[str]:
    text = _clean_text(text)
    if not text:
        return []
    if len(text) <= chunk_chars:
        return [text]
    chunks: List[str] = []
    start = 0
    while start < len(text):
        end = min(len(text), start + chunk_chars)
        # Try to cut at a sentence boundary
        cut = text.rfind(". ", start, end)
        if cut == -1 or cut <= start + int(0.5 * chunk_chars):
            cut = end
        chunks.append(text[start:cut].strip())
        start = cut
    return [c for c in chunks if c]


def _get_genai_client():
    if genai is None:
        raise RuntimeError("google-genai is not installed; cannot embed.")
    use_vertex = os.getenv("GOOGLE_GENAI_USE_VERTEXAI", "true").lower() in {"1", "true", "yes"}
    project = os.getenv("GOOGLE_CLOUD_PROJECT")
    location = os.getenv("GOOGLE_CLOUD_LOCATION") or os.getenv("GOOGLE_CLOUD_REGION")
    if use_vertex and project and location:
        return genai.Client(vertexai=True, project=project, location=location)
    # Fallback: let SDK infer from env or ADC
    return genai.Client()


def _embed_texts(texts: List[str]) -> np.ndarray:
    """Embed a list of strings using Vertex AI embeddings via google-genai.

    Tries modern client.models.* APIs first, then legacy client.embeddings.* APIs.
    Returns an array of shape (len(texts), dim) dtype float32. If no supported
    method exists, returns an array of shape (len(texts), 0) so callers can
    decide to export docs JSONL instead.
    """
    if not texts:
        return np.zeros((0, 0), dtype=np.float32)
    client = _get_genai_client()
    vectors: List[List[float]] = []

    # Modern API: batch
    if hasattr(client, "models") and hasattr(client.models, "batch_embed_contents"):
        batch_size = int(os.getenv("EMBED_BATCH", "32"))
        for i in range(0, len(texts), batch_size):
            batch = texts[i : i + batch_size]
            try:
                resp = client.models.batch_embed_contents(model=EMBEDDING_MODEL, contents=batch)
                embs = getattr(resp, "embeddings", None) or []
                for e in embs:
                    vectors.append(list(getattr(e, "values", [])))
            except Exception as e:  # pragma: no cover
                LOGGER.error("Batch embed via models.* failed: %s", e)
                raise
        dim = len(vectors[0]) if vectors and vectors[0] else 0
        arr = np.zeros((len(texts), dim), dtype=np.float32) if dim else np.zeros((len(texts), 0), dtype=np.float32)
        for i, v in enumerate(vectors):
            if v:
                arr[i, : len(v)] = np.array(v, dtype=np.float32)
        return arr

    # Modern API: single
    if hasattr(client, "models") and hasattr(client.models, "embed_content"):
        for t in texts:
            try:
                resp = client.models.embed_content(model=EMBEDDING_MODEL, content=t)
                emb = getattr(resp, "embedding", None)
                vectors.append(list(getattr(emb, "values", [])) if emb is not None else [])
            except Exception as e:  # pragma: no cover
                LOGGER.error("Embed via models.embed_content failed: %s", e)
                raise
        dim = len(vectors[0]) if vectors and vectors[0] else 0
        arr = np.zeros((len(texts), dim), dtype=np.float32) if dim else np.zeros((len(texts), 0), dtype=np.float32)
        for i, v in enumerate(vectors):
            if v:
                arr[i, : len(v)] = np.array(v, dtype=np.float32)
        return arr

    # Legacy API: batch
    if hasattr(client, "embeddings") and hasattr(client.embeddings, "embed_contents"):
        batch_size = int(os.getenv("EMBED_BATCH", "32"))
        for i in range(0, len(texts), batch_size):
            batch = texts[i : i + batch_size]
            resp = client.embeddings.embed_contents(model=EMBEDDING_MODEL, contents=batch)
            embs = getattr(resp, "embeddings", None) or []
            for e in embs:
                vectors.append(list(getattr(e, "values", [])))
        dim = len(vectors[0]) if vectors and vectors[0] else 0
        arr = np.zeros((len(texts), dim), dtype=np.float32) if dim else np.zeros((len(texts), 0), dtype=np.float32)
        for i, v in enumerate(vectors):
            if v:
                arr[i, : len(v)] = np.array(v, dtype=np.float32)
        return arr

    # Legacy API: single
    if hasattr(client, "embeddings") and hasattr(client.embeddings, "embed_content"):
        for t in texts:
            resp = client.embeddings.embed_content(model=EMBEDDING_MODEL, content=t)
            emb = getattr(resp, "embedding", None)
            vectors.append(list(getattr(emb, "values", [])) if emb is not None else [])
        dim = len(vectors[0]) if vectors and vectors[0] else 0
        arr = np.zeros((len(texts), dim), dtype=np.float32) if dim else np.zeros((len(texts), 0), dtype=np.float32)
        for i, v in enumerate(vectors):
            if v:
                arr[i, : len(v)] = np.array(v, dtype=np.float32)
        return arr

    LOGGER.error("No supported embeddings method found in google-genai client.")
    return np.zeros((len(texts), 0), dtype=np.float32)


def _cosine_sim(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    if a.size == 0 or b.size == 0:
        return np.zeros((a.shape[0], b.shape[0]), dtype=np.float32)
    a_norm = a / (np.linalg.norm(a, axis=1, keepdims=True) + 1e-8)
    b_norm = b / (np.linalg.norm(b, axis=1, keepdims=True) + 1e-8)
    return np.dot(a_norm, b_norm.T)


def _row_to_dict(row) -> Dict[str, Any]:
    try:
        # Some Arrow row objects expose ._asdict()
        if hasattr(row, "_asdict"):
            return dict(row._asdict())  # type: ignore[attr-defined]
        # datasets' Row supports mapping-like access
        return {k: row[k] for k in row.keys()}  # type: ignore[attr-defined]
    except Exception:
        try:
            return dict(row)
        except Exception:
            return {}


def _extract_text_any(obj: Any) -> str:
    try:
        if isinstance(obj, str):
            return obj
        if isinstance(obj, list):
            parts = [_extract_text_any(x) for x in obj]
            return "\n".join(p for p in parts if p)
        if isinstance(obj, dict):
            # Prefer common text fields first
            for k in ("text", "content", "body", "page_content", "raw", "chunk", "content_text"):
                v = obj.get(k)
                if v:
                    return str(v)
            parts = [_extract_text_any(v) for v in obj.values()]
            return "\n".join(p for p in parts if p)
    except Exception:
        return ""
    return ""


def _load_guidelines(limit: int = MAX_DOCS) -> List[Dict[str, Any]]:
    docs: List[Dict[str, Any]] = []
    # Try native dataset (streaming) first
    try:
        ds = load_dataset("epfl-llm/guidelines", split="train", streaming=True)
        for i, row in enumerate(ds):
            if i >= limit:
                break
            row = _row_to_dict(row)
            # Extract aggressively from any nested structure
            text = _extract_text_any(row)
            title = row.get("title") or row.get("page_title") or row.get("heading") or row.get("topic") or "Guideline"
            url = row.get("url") or row.get("link") or ""
            clean = _clean_text(text)
            if not clean:
                continue
            for ci, chunk in enumerate(_chunk_text(clean)):
                docs.append({
                    "id": f"guidelines_{i}_{ci}",
                    "source": "Guidelines",
                    "url": str(url),
                    "title": str(title),
                    "text": chunk,
                })
    except Exception as e:
        LOGGER.warning("Guidelines streaming load failed: %s", e)

    # Fallback: direct JSONL download if nothing collected
    if not docs:
        try:
            url = "https://huggingface.co/datasets/epfl-llm/guidelines/resolve/main/open_guidelines.jsonl"
            with requests.get(url, timeout=120, stream=True, headers={"User-Agent": "rag-index-builder/1.0"}) as resp:
                if resp.status_code not in (200, 206):
                    LOGGER.warning("Failed to fetch guidelines JSONL: HTTP %s", resp.status_code)
                else:
                    seen = 0
                    for line in resp.iter_lines(decode_unicode=True):
                        if seen >= limit:
                            break
                        if not line:
                            continue
                        try:
                            obj = json.loads(line)
                        except Exception:
                            continue
                        # Prefer explicit fields
                        text = obj.get("text") or obj.get("content") or obj.get("body") or ""
                        if not text:
                            # Many lines store content under 'contents' array
                            text = _extract_text_any(obj.get("contents") or obj.get("chunks") or obj.get("paragraphs") or obj)
                        title = obj.get("title") or obj.get("page_title") or obj.get("heading") or "Guideline"
                        link = obj.get("url") or obj.get("link") or ""
                        clean = _clean_text(text)
                        if not clean:
                            continue
                        for ci, chunk in enumerate(_chunk_text(clean)):
                            docs.append({
                                "id": f"guidelines_json_{seen}_{ci}",
                                "source": "Guidelines",
                                "url": str(link),
                                "title": str(title),
                                "text": chunk,
                            })
                        seen += 1
        except Exception as e:
            LOGGER.warning("Guidelines JSONL fetch failed: %s", e)

    return docs


def _load_medical_dialog(limit: int = MAX_DOCS) -> List[Dict[str, Any]]:
    try:
        ds = load_dataset("UCSD26/medical_dialog", split="train", trust_remote_code=True)
    except Exception as e:
        LOGGER.warning(
            "Failed to load UCSD26/medical_dialog dataset (will continue without it): %s",
            e,
        )
        return []
    docs: List[Dict[str, Any]] = []
    for i, row in enumerate(ds):
        if i >= limit:
            break
        row = _row_to_dict(row)
        dialog = row.get("dialog") or row.get("conversation") or row.get("utterances")
        if isinstance(dialog, list):
            joined = " ".join(str(t) for t in dialog)
        else:
            joined = row.get("text") or row.get("content") or ""
        clean = _clean_text(joined)
        if not clean:
            continue
        for ci, chunk in enumerate(_chunk_text(clean)):
            docs.append(
                {
                    "id": f"medical_dialog_{i}_{ci}",
                    "source": "MedicalDialog",
                    "url": "",
                    "title": f"MedicalDialog #{i}",
                    "text": chunk,
                }
            )
    return docs


def build_index(force_rebuild: bool = False) -> Tuple[int, int]:
    """Build the local evidence index. Returns (num_docs, dim)."""
    _ensure_index_dir()
    if os.path.exists(META_PATH) and os.path.exists(EMB_PATH) and not force_rebuild:
        # Load and report
        meta_count = sum(1 for _ in open(META_PATH, "r", encoding="utf-8"))
        vecs = np.load(EMB_PATH)
        return meta_count, vecs.shape[1] if vecs.ndim == 2 else 0

    LOGGER.info("Loading datasets (limit per dataset=%s)", MAX_DOCS)
    g_docs = _load_guidelines()
    m_docs = _load_medical_dialog()
    all_docs = g_docs + m_docs
    if not all_docs:
        LOGGER.warning("No documents loaded from datasets; skipping index build.")
        return 0, 0

    texts = [d["text"] for d in all_docs]
    LOGGER.info("Embedding %d chunks with model %s", len(texts), EMBEDDING_MODEL)
    vecs = _embed_texts(texts)

    # Persist
    with open(META_PATH, "w", encoding="utf-8") as f:
        for d in all_docs:
            f.write(json.dumps(d, ensure_ascii=False) + "\n")
    np.save(EMB_PATH, vecs.astype(np.float32))
    return len(all_docs), vecs.shape[1] if vecs.ndim == 2 else 0


def _load_index() -> Tuple[List[Dict[str, Any]], np.ndarray]:
    if not (os.path.exists(META_PATH) and os.path.exists(EMB_PATH)):
        raise FileNotFoundError("Index not found. Please run the index builder first.")
    meta: List[Dict[str, Any]] = [json.loads(l) for l in open(META_PATH, "r", encoding="utf-8")]
    vecs = np.load(EMB_PATH)
    return meta, vecs


def search(query: str, top_k: int = 8) -> List[Dict[str, Any]]:
    meta, vecs = _load_index()
    q_vec = _embed_texts([query])
    if q_vec.size == 0:
        return []
    # Vector similarity
    sims = _cosine_sim(q_vec, vecs)[0]
    # BM25 over tokenized text
    tokenized = [(d.get("text") or "").split() for d in meta]
    bm25 = BM25Okapi(tokenized) if tokenized else None
    bm_scores = np.array(bm25.get_scores(query.split()), dtype=float) if bm25 else np.zeros(len(meta), dtype=float)
    # Normalize to 0..1
    sims_norm = (sims - sims.min()) / (sims.max() - sims.min() + 1e-8) if sims.size and sims.max() > sims.min() else sims
    bm_norm = (bm_scores - bm_scores.min()) / (bm_scores.max() - bm_scores.min() + 1e-8) if bm_scores.size and bm_scores.max() > bm_scores.min() else bm_scores
    alpha = float(os.getenv("HYBRID_ALPHA", "0.5"))
    hybrid = alpha * sims_norm + (1 - alpha) * bm_norm
    top_idx = np.argsort(-hybrid)[:top_k]
    results: List[Dict[str, Any]] = []
    for idx in top_idx:
        d = meta[int(idx)]
        results.append({
            "source": d.get("source", ""),
            "id": d.get("id", str(idx)),
            "title": d.get("title", ""),
            "snippet": d.get("text", "")[:600],
            "url": d.get("url", ""),
            "score": float(hybrid[int(idx)]),
        })
    return results


def index_exists() -> bool:
    return os.path.exists(META_PATH) and os.path.exists(EMB_PATH)


def index_info() -> Dict[str, Any]:
    """Return basic index info without raising if absent, including per-source counts."""
    info: Dict[str, Any] = {"exists": False, "documents": 0, "dim": 0, "index_dir": INDEX_DIR, "source_counts": {}}
    if not index_exists():
        return info
    try:
        meta: List[Dict[str, Any]] = [json.loads(l) for l in open(META_PATH, "r", encoding="utf-8")]
        vecs = np.load(EMB_PATH)
        counts: Dict[str, int] = {}
        for d in meta:
            src = d.get("source") or "unknown"
            counts[src] = counts.get(src, 0) + 1
        info.update({
            "exists": True,
            "documents": len(meta),
            "dim": int(vecs.shape[1]) if vecs.ndim == 2 else 0,
            "source_counts": counts,
        })
    except Exception as e:
        LOGGER.warning("Failed to read index metadata: %s", e)
    return info


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    export_path = os.getenv("EXPORT_DOCS_JSONL")
    if export_path:
        g_docs = _load_guidelines()
        m_docs = _load_medical_dialog()
        all_docs = g_docs + m_docs
        os.makedirs(os.path.dirname(export_path), exist_ok=True)
        with open(export_path, "w", encoding="utf-8") as f:
            for d in all_docs:
                f.write(json.dumps(d, ensure_ascii=False) + "\n")
        print(json.dumps({"exported": len(all_docs), "path": os.path.abspath(export_path)}))
    else:
        n, d = build_index(force_rebuild=False)
        print(json.dumps({"documents": n, "dim": d, "index_dir": INDEX_DIR}))
