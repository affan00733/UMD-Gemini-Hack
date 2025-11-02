"""
Vertex AI Search (Discovery Engine) retrieval.
Configure via env:
- DISCOVERY_ENGINE_SERVING_CONFIG (full resource name, preferred)
- DISCOVERY_ENGINE_PROJECT (defaults to GOOGLE_CLOUD_PROJECT)
- DISCOVERY_ENGINE_LOCATION (e.g., global or us)
- DISCOVERY_ENGINE_COLLECTION (e.g., default_collection)
- DISCOVERY_ENGINE_DATASTORE (datastore to search)
"""
from __future__ import annotations

import os
from typing import List, Dict, Any
from google.cloud import discoveryengine_v1 as de


def _search_client():
    return de.SearchServiceClient()


def _serving_config_path(client: de.SearchServiceClient) -> str:
    full = os.getenv("DISCOVERY_ENGINE_SERVING_CONFIG")
    if full:
        return full
    project = os.getenv("DISCOVERY_ENGINE_PROJECT") or os.getenv("GOOGLE_CLOUD_PROJECT")
    location = os.getenv("DISCOVERY_ENGINE_LOCATION", "global")
    collection = os.getenv("DISCOVERY_ENGINE_COLLECTION", "default_collection")
    datastore = os.getenv("DISCOVERY_ENGINE_DATASTORE")
    if not (project and datastore):
        raise ValueError("Must set DISCOVERY_ENGINE_DATASTORE and project (DISCOVERY_ENGINE_PROJECT/GOOGLE_CLOUD_PROJECT)")
    # Newer client supports collection in path helper; if not, fall back.
    try:
        return client.serving_config_path(project=project, location=location, data_store=datastore, serving_config="default_config")
    except TypeError:
        # Older signature may include collection
        return client.serving_config_path(project=project, location=location, collection=collection, data_store=datastore, serving_config="default_config")


def search(query: str, page_size: int = 8) -> List[Dict[str, Any]]:
    client = _search_client()
    serving_config = _serving_config_path(client)
    request = de.SearchRequest(serving_config=serving_config, query=query, page_size=page_size)
    results: List[Dict[str, Any]] = []
    resp_iter = client.search(request=request)
    for result in resp_iter:
        doc = result.document
        meta = dict(doc.derived_struct_data) if doc.derived_struct_data else {}
        results.append({
            "source": meta.get("source", "VertexSearch"),
            "id": doc.id,
            "title": meta.get("title", doc.id),
            "snippet": meta.get("snippet", meta.get("text", ""))[:600],
            "url": meta.get("url", ""),
            "score": float(getattr(result, "score", 0.0)),
        })
    return results
