#!/usr/bin/env python3
"""
Create a Vertex AI Search (Discovery Engine) data store and import documents inline
from epfl-llm/guidelines open_guidelines.jsonl. This avoids needing gcloud CLI
support and GCS buckets.

Env vars:
- PROJECT_ID (or GOOGLE_CLOUD_PROJECT)
- LOCATION (e.g., global)
- DATA_STORE_ID (e.g., health-guidelines)
- MAX_DOCS (optional; default 300)

Usage:
  python backend/tools/vertex_search_ingest.py
"""
from __future__ import annotations

import os
import sys
import json
import time
import requests

from google.api_core.exceptions import AlreadyExists, PermissionDenied
from google.cloud import discoveryengine_v1 as de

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


def require_env(name: str) -> str:
    val = os.getenv(name) or (os.getenv("GOOGLE_CLOUD_PROJECT") if name == "PROJECT_ID" else None)
    if not val:
        print(json.dumps({"error": f"Missing env {name}"}))
        sys.exit(2)
    return val


def main():
    project = require_env("PROJECT_ID")
    location = require_env("LOCATION")
    data_store_id = require_env("DATA_STORE_ID")
    max_docs = int(os.getenv("MAX_DOCS", "300"))

    collection = "default_collection"
    branch = "default_branch"

    # Create data store if needed
    ds_client = de.DataStoreServiceClient()
    data_store_name = f"projects/{project}/locations/{location}/collections/{collection}/dataStores/{data_store_id}"

    if os.getenv("SKIP_CREATE_DATA_STORE", "false").lower() in {"1", "true", "yes"}:
        print(json.dumps({"message": "Skipping data store creation per env", "name": data_store_name}))
    else:
        try:
            ds_client.create_data_store(
                parent=f"projects/{project}/locations/{location}/collections/{collection}",
                data_store=de.DataStore(display_name=data_store_id, industry_vertical=de.IndustryVertical.GENERIC),
                data_store_id=data_store_id,
            )
            print(json.dumps({"message": "Data store create started", "name": data_store_name}))
            # Creation is typically fast; brief wait
            time.sleep(2)
        except AlreadyExists:
            print(json.dumps({"message": "Data store already exists", "name": data_store_name}))
        except PermissionDenied as e:
            print(json.dumps({"warning": "Permission denied creating data store; continuing to import if it exists", "error": str(e)[:200]}))

    # Prepare inline documents
    docs = []
    count = 0
    with requests.get(URL, stream=True, timeout=180, headers={"User-Agent": "vertex-search-ingest/1.0"}) as resp:
        resp.raise_for_status()
        for line in resp.iter_lines(decode_unicode=True):
            if count >= max_docs:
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
            text = " ".join(str(text).split()).strip()
            if not text:
                continue
            doc = de.Document(
                id=f"guidelines_{count}",
                content=de.Document.Content(string_content=text, mime_type="text/plain"),
                derived_struct_data={
                    "title": str(title),
                    "url": str(url),
                    "source": "Guidelines",
                },
            )
            docs.append(doc)
            count += 1

    if not docs:
        print(json.dumps({"error": "No documents parsed from guidelines JSONL"}))
        sys.exit(3)

    # Import inline
    doc_client = de.DocumentServiceClient()
    parent_branch = f"projects/{project}/locations/{location}/collections/{collection}/dataStores/{data_store_id}/branches/{branch}"
    request = de.ImportDocumentsRequest(
        parent=parent_branch,
        inline_source=de.ImportDocumentsRequest.InlineSource(documents=docs),
        reconciliation_mode=de.ImportDocumentsRequest.ReconciliationMode.INCREMENTAL,
    )
    op = doc_client.import_documents(request=request)
    result = op.result(timeout=1800)
    print(json.dumps({"imported": count, "parent": parent_branch, "status": str(result)[:120]}))


if __name__ == "__main__":
    main()
