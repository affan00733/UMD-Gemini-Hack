"""
Optional Postgres persistence using SQLAlchemy and pgvector.
If DB_URL is not set, functions no-op and return in-memory fallbacks.
"""
from __future__ import annotations

import os
from typing import Optional, Dict, Any
from contextlib import contextmanager

from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine

DB_URL = os.getenv("DB_URL")  # e.g., postgresql+psycopg://user:pass@host:5432/dbname
_engine: Optional[Engine] = None


def init_engine() -> Optional[Engine]:
    global _engine
    if DB_URL and _engine is None:
        _engine = create_engine(DB_URL, pool_pre_ping=True, future=True)
    return _engine


@contextmanager
def get_conn():
    eng = init_engine()
    if not eng:
        yield None
        return
    with eng.begin() as conn:
        yield conn


def ensure_schema() -> None:
    eng = init_engine()
    if not eng:
        return
    ddl = """
    create extension if not exists vector;
    create table if not exists encounters (
        id uuid primary key,
        user_id text,
        created_at timestamptz default now(),
        triage_level text,
        status text
    );
    create table if not exists artifacts (
        encounter_id uuid references encounters(id) on delete cascade,
        kind text,
        data jsonb
    );
    """
    with eng.begin() as conn:
        for stmt in ddl.split(";"):
            s = stmt.strip()
            if s:
                conn.execute(text(s))


def persist_encounter(enc_id: str, level: str, bundle: Dict[str, Any], user_id: Optional[str] = None) -> None:
    with get_conn() as conn:
        if not conn:
            return
        conn.execute(text("insert into encounters (id, user_id, triage_level, status) values (:id,:uid,:lvl,:st) on conflict (id) do nothing"),
                     {"id": enc_id, "uid": user_id, "lvl": level, "st": "complete"})
        for kind in ("symptom", "context", "evidence", "explanation"):
            if kind in bundle:
                conn.execute(text("insert into artifacts (encounter_id, kind, data) values (:id,:k,:d)"),
                             {"id": enc_id, "k": kind, "d": bundle[kind]})


def load_encounter(enc_id: str) -> Optional[Dict[str, Any]]:
    with get_conn() as conn:
        if not conn:
            return None
        row = conn.execute(text("select id, user_id, triage_level, status from encounters where id=:id"), {"id": enc_id}).mappings().first()
        if not row:
            return None
        arts = conn.execute(text("select kind, data from artifacts where encounter_id=:id"), {"id": enc_id}).mappings().all()
        bundle = {a["kind"]: a["data"] for a in arts}
        return {"id": row["id"], "user_id": row["user_id"], "triage_level": row["triage_level"], "status": row["status"], "artifacts": bundle}

