#!/usr/bin/env python3
"""
Create a Vertex AI Search data store (if permitted) and import documents via GCS JSONL.
This avoids inline Document content API differences.

Steps:
- Export guidelines JSONL locally if not present
- Create a regional GCS bucket
- Upload JSONL
- Create Discovery Engine data store (skip if missing IAM)
- Import documents from GCS source

Env:
- PROJECT_ID, LOCATION (e.g., global), DATA_STORE_ID
- BUCKET_REGION (e.g., us-central1), BUCKET_NAME (optional; default PROJECT_ID-vertex-search-us)
- LOCAL_JSONL (optional; default ../../rag_index/guidelines_docs.jsonl)
"""
from __future__ import annotations

import os, sys, json, subprocess, time
from google.api_core.exceptions import AlreadyExists, PermissionDenied
from google.cloud import discoveryengine_v1 as de
from google.cloud import storage

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../"))
DEFAULT_JSONL = os.path.join(ROOT, "rag_index/guidelines_docs_vertex.jsonl")


def sh(cmd: list[str]) -> tuple[int, str, str]:
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    out, err = p.communicate()
    return p.returncode, out, err


def ensure_local_jsonl(path: str) -> None:
    if os.path.exists(path) and os.path.getsize(path) > 0:
        return
    # generate via exporter
    code = os.system(f"python {os.path.join(ROOT, 'backend/tools/export_guidelines_vertex_jsonl.py')} {path}")
    if code != 0 or not os.path.exists(path):
        print(json.dumps({"error": "Failed to produce local JSONL"}))
        sys.exit(2)


def ensure_bucket(project: str, region: str, name: str) -> None:
    client = storage.Client(project=project)
    bucket = client.bucket(name)
    if bucket.exists():
        return
    bucket.storage_class = "STANDARD"
    client.create_bucket(bucket, location=region)


def upload_jsonl(project: str, bucket: str, local_path: str) -> str:
    client = storage.Client(project=project)
    b = client.bucket(bucket)
    blob = b.blob(os.path.basename(local_path))
    blob.upload_from_filename(local_path)
    return f"gs://{bucket}/{blob.name}"


def create_datastore_if_allowed(project: str, location: str, data_store_id: str) -> None:
    try:
        ds_client = de.DataStoreServiceClient()
        ds_client.create_data_store(
            parent=f"projects/{project}/locations/{location}/collections/default_collection",
            data_store=de.DataStore(display_name=data_store_id, industry_vertical=de.IndustryVertical.GENERIC),
            data_store_id=data_store_id,
        )
        time.sleep(2)
    except AlreadyExists:
        pass
    except PermissionDenied:
        # Skip creation; assume it exists or will be created via console
        pass


def import_from_gcs(project: str, location: str, data_store_id: str, gcs_uri: str) -> None:
    doc_client = de.DocumentServiceClient()
    parent_branch = f"projects/{project}/locations/{location}/collections/default_collection/dataStores/{data_store_id}/branches/default_branch"
    req = de.ImportDocumentsRequest(
        parent=parent_branch,
        gcs_source=de.GcsSource(input_uris=[gcs_uri]),
        reconciliation_mode=de.ImportDocumentsRequest.ReconciliationMode.INCREMENTAL,
    )
    op = doc_client.import_documents(request=req)
    res = op.result(timeout=1800)
    print(json.dumps({"imported": True, "gcs": gcs_uri, "status": str(res)[:120]}))


def main():
    project = os.getenv("PROJECT_ID") or os.getenv("GOOGLE_CLOUD_PROJECT")
    location = os.getenv("LOCATION") or "global"
    data_store_id = os.getenv("DATA_STORE_ID") or "health-guidelines"
    bucket_region = os.getenv("BUCKET_REGION") or "us-central1"
    bucket_name = os.getenv("BUCKET_NAME") or f"{project}-vertex-search-us"
    local_jsonl = os.getenv("LOCAL_JSONL") or DEFAULT_JSONL
    if not project:
        print(json.dumps({"error": "Missing PROJECT_ID/GOOGLE_CLOUD_PROJECT"})); sys.exit(2)

    ensure_local_jsonl(local_jsonl)
    ensure_bucket(project, bucket_region, bucket_name)
    gcs_uri = upload_jsonl(project, bucket_name, local_jsonl)
    create_datastore_if_allowed(project, location, data_store_id)
    import_from_gcs(project, location, data_store_id, gcs_uri)


if __name__ == "__main__":
    main()
