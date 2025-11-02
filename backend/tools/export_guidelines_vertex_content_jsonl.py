#!/usr/bin/env python3
"""
Export epfl-llm/guidelines as Discovery Engine Document JSONL using content.rawBytes (base64)
with minimal structData. Also chunk long texts to stay well below per-document size limits
(e.g., 80k characters per chunk).

Each JSONL line is:
{
  "id": "guidelines_{i}_{chunk}",
  "content": { "mimeType": "text/plain", "rawBytes": "<base64>"},
  "structData": { "title": "...", "url": "...", "source": "Guidelines", "chunk": n }
}
"""
from __future__ import annotations

import os, sys, json, base64, requests
from typing import List

OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.abspath(os.path.join(os.path.dirname(__file__), "../../rag_index/guidelines_docs_vertex_content.jsonl"))
os.makedirs(os.path.dirname(OUT), exist_ok=True)
URL = "https://huggingface.co/datasets/epfl-llm/guidelines/resolve/main/open_guidelines.jsonl"
CHUNK_CHARS = int(os.getenv("CHUNK_CHARS", "80000"))
MAX_DOCS = int(os.getenv("MAX_DOCS", "40000"))


def extract_text_any(obj):
    if obj is None:
        return ""
    if isinstance(obj, str):
        return obj
    if isinstance(obj, list):
        return "\n".join([extract_text_any(x) for x in obj if x])
    if isinstance(obj, dict):
        for k in ("text","content","body","page_content","raw","chunk","content_text"):
            if k in obj and obj[k]:
                return str(obj[k])
        return "\n".join([extract_text_any(v) for v in obj.values() if v])
    return ""


def chunk_text(text: str, size: int) -> List[str]:
    text = " ".join(text.split()).strip()
    if not text:
        return []
    if len(text) <= size:
        return [text]
    out = []
    i = 0
    while i < len(text):
        j = min(len(text), i + size)
        # try to cut at a sentence boundary
        cut = text.rfind(". ", i, j)
        if cut == -1 or cut <= i + size // 2:
            cut = j
        out.append(text[i:cut].strip())
        i = cut
    return [c for c in out if c]

count = 0
written = 0
with requests.get(URL, stream=True, timeout=300, headers={"User-Agent": "vertex-doc-export/1.1"}) as resp:
    resp.raise_for_status()
    with open(OUT, "w", encoding="utf-8") as f:
        for line in resp.iter_lines(decode_unicode=True):
            if count >= MAX_DOCS:
                break
            if not line:
                continue
            try:
                obj = json.loads(line)
            except Exception:
                continue
            text = obj.get("text") or obj.get("content") or obj.get("body") or ""
            if not text:
                text = extract_text_any(obj.get("contents") or obj.get("paragraphs") or obj.get("chunks") or obj)
            title = obj.get("title") or obj.get("page_title") or obj.get("heading") or "Guideline"
            url = obj.get("url") or obj.get("link") or ""
            chunks = chunk_text(text, CHUNK_CHARS)
            if not chunks:
                continue
            for ci, c in enumerate(chunks):
                raw = base64.b64encode(c.encode("utf-8")).decode("ascii")
                doc = {
                    "id": f"guidelines_{count}_{ci}",
                    "content": {
                        "mimeType": "text/plain",
                        "rawBytes": raw
                    },
                    "structData": {
                        "title": str(title),
                        "url": str(url),
                        "source": "Guidelines",
                        "chunk": ci
                    }
                }
                f.write(json.dumps(doc, ensure_ascii=False) + "\n")
                written += 1
            count += 1

print(json.dumps({"exported_docs": written, "source_records": count, "path": OUT}))

