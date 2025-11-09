from typing import Dict, Any
from datetime import datetime
from google.cloud import bigquery
from .config import settings

_client = None

def _bq_client():
    global _client
    if _client is None:
        _client = bigquery.Client(project=settings.gcp_project)
    return _client


def log_triage(uid: str | None, locale: str, raw_input: str, payload: Dict[str, Any]):
    if not settings.bigquery_dataset or not settings.bigquery_table:
        return
    table_id = f"{_bq_client().project}.{settings.bigquery_dataset}.{settings.bigquery_table}"
    row = {
        "uid": uid or "anon",
        "timestamp": datetime.utcnow().isoformat(),
        "locale": locale,
        "raw_input": raw_input,
        "context": payload.get("context"),
        "symptoms": payload.get("symptoms"),
        "evidence": payload.get("evidence"),
        "plan": payload.get("plan"),
    }
    errors = _bq_client().insert_rows_json(table_id, [row])
    if errors:
        print("[Sanare][BQ] insert errors:", errors)

