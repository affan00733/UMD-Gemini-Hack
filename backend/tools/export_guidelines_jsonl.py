#!/usr/bin/env python3
"""
Download epfl-llm/guidelines open_guidelines.jsonl and convert it into our simple doc JSONL
{id, source, url, title, text} suitable for Vertex AI Search import.
"""
import sys, os, json
import requests

OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), "../../rag_index/guidelines_docs.jsonl")
OUT = os.path.abspath(OUT)
os.makedirs(os.path.dirname(OUT), exist_ok=True)
URL = "https://huggingface.co/datasets/epfl-llm/guidelines/resolve/main/open_guidelines.jsonl"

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

count = 0
with requests.get(URL, stream=True, timeout=120, headers={"User-Agent":"guidelines-export/1.0"}) as resp:
    resp.raise_for_status()
    with open(OUT, "w", encoding="utf-8") as f:
        for line in resp.iter_lines(decode_unicode=True):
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
            text = " ".join(str(text).split()).strip()
            if not text:
                continue
            out = {
                "id": f"guidelines_{count}",
                "source": "Guidelines",
                "url": str(url),
                "title": str(title),
                "text": text,
            }
            f.write(json.dumps(out, ensure_ascii=False) + "\n")
            count += 1
print(json.dumps({"exported": count, "path": OUT}))

