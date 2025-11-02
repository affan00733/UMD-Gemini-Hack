"""
Agents and orchestration for triage using LangGraph-like state transitions.
If langgraph is unavailable, we implement a simple sequential flow.
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field
import time
import os
import asyncio

from . import rag, pubmed
try:
    from . import vertex_search
except Exception:  # optional
    vertex_search = None  # type: ignore

# Contracts
class SymptomIntake(BaseModel):
    normalized_symptoms: List[Dict[str, Any]]
    red_flags: List[str]
    vitals_requested: List[str]
    initial_triage_level: str
    followup_questions: List[str]
    assumptions: List[str] = Field(default_factory=list)
    timestamp: float = Field(default_factory=lambda: time.time())

class ContextSummary(BaseModel):
    demographics: Dict[str, Any]
    conditions: List[Dict[str, Any]]
    medications: List[Dict[str, Any]]
    allergies: List[Dict[str, Any]]
    recent_vitals: Dict[str, Any] = Field(default_factory=dict)
    context_warnings: List[str] = Field(default_factory=list)
    assumptions: List[str] = Field(default_factory=list)
    timestamp: float = Field(default_factory=lambda: time.time())

class EvidenceItem(BaseModel):
    source: str
    id: str
    title: str
    snippet: str
    url: str

class EvidenceSet(BaseModel):
    evidence: List[EvidenceItem]
    coverage: Dict[str, Any]
    limitations: List[str] = Field(default_factory=list)
    timestamp: float = Field(default_factory=lambda: time.time())

class ExplanationPlan(BaseModel):
    differential: List[Dict[str, Any]]
    urgency: str
    do_now: List[str]
    what_to_track: List[str]
    questions_for_doctor: List[str]
    citations: List[Dict[str, str]]
    disclaimer: str
    assumptions: List[str] = Field(default_factory=list)
    timestamp: float = Field(default_factory=lambda: time.time())


# Simple implementations (placeholder prompt logic lives in main.py)

def symptom_agent(query: str, locale: str = "en") -> SymptomIntake:
    # Minimal deterministic symptom extraction (placeholder)
    q = query.lower()
    normalized = []
    red = []
    if "chest" in q and "pain" in q:
        normalized.append({"name": "chest pain", "snomed": "29857009", "onset": None, "severity": None, "laterality": None, "modifiers": []})
        red.append("chest pain")
    return SymptomIntake(
        normalized_symptoms=normalized or [{"name": "symptom", "snomed": None}],
        red_flags=red,
        vitals_requested=["heart_rate", "bp", "temperature"],
        initial_triage_level="urgent" if red else "routine",
        followup_questions=["When did it start?", "Any shortness of breath?"],
        assumptions=["No known heart disease unless provided"],
    )


def context_agent(profile: Optional[Dict[str, Any]] = None) -> ContextSummary:
    demographics = {"age": profile.get("age"), "sex": profile.get("sex"), "pregnancy_status": profile.get("pregnancy_status")} if profile else {"age": None, "sex": None, "pregnancy_status": None}
    return ContextSummary(
        demographics=demographics,
        conditions=profile.get("conditions", []) if profile else [],
        medications=profile.get("meds", []) if profile else [],
        allergies=profile.get("allergies", []) if profile else [],
        recent_vitals={},
        context_warnings=["Allergy risk"] if profile and profile.get("allergies") else [],
        assumptions=[],
    )


def research_agent(query: str, top_k: int = 8) -> EvidenceSet:
    items: List[EvidenceItem] = []
    limitations: List[str] = []

    # 1) Vertex AI Search (Discovery Engine), if configured
    if vertex_search and os.getenv("DISCOVERY_ENGINE_DATASTORE"):
        try:
            vs = vertex_search.search(query, page_size=top_k)
            items.extend([EvidenceItem(**v) for v in vs])
        except Exception as e:
            limitations.append(f"VertexSearch failed: {e}")

    # 2) Local RAG
    if rag.index_exists():
        try:
            results = rag.search(query, top_k=top_k)
            items.extend([EvidenceItem(**{k: str(v) if k in {"source", "id", "title", "snippet", "url"} else v for k, v in r.items()}) for r in results])
        except Exception as e:
            limitations.append(f"RAG failed: {e}")
    else:
        limitations.append("RAG index missing")

    # 3) PubMed live
    try:
        loop_running = False
        try:
            loop = asyncio.get_running_loop()
            loop_running = loop.is_running()
        except RuntimeError:
            loop_running = False
        if loop_running:
            limitations.append("PubMed skipped in async context to avoid blocking event loop")
        else:
            pm = asyncio.run(pubmed.search(query, retmax=3))
            items.extend([EvidenceItem(**p) for p in pm])
    except Exception as e:
        limitations.append(f"PubMed failed: {e}")

    coverage = {
        "num_sources": len(items),
        "guidelines": sum(1 for i in items if "Guideline" in (i.source or i.title)),
        "pubmed": sum(1 for i in items if (i.source or "").lower().startswith("pubmed")),
        "vertex_search": sum(1 for i in items if (i.source or "").lower().startswith("vertex")),
    }
    return EvidenceSet(evidence=items, coverage=coverage, limitations=limitations)


def explanation_agent(symptom: SymptomIntake, context: ContextSummary, evidence: EvidenceSet, gemini_json: Dict[str, Any]) -> ExplanationPlan:
    # Validate that gemini_json matches the structure; fallback to minimal plan if needed
    try:
        # Pass-through: let Pydantic validate keys
        citations = gemini_json.get("citations", [])
        if not citations and evidence.evidence:
            # Build citations from evidence when missing
            citations = [{"label": e.title, "url": e.url} for e in evidence.evidence[:2]]
        plan = ExplanationPlan(
            differential=gemini_json.get("differential", []),
            urgency=gemini_json.get("urgency", "routine"),
            do_now=gemini_json.get("do_now", []),
            what_to_track=gemini_json.get("what_to_track", []),
            questions_for_doctor=gemini_json.get("questions_for_doctor", []),
            citations=citations,
            disclaimer=gemini_json.get("disclaimer", "Educational info, not a diagnosis."),
            assumptions=gemini_json.get("assumptions", []),
        )
        return plan
    except Exception:
        # Conservative fallback
        return ExplanationPlan(
            differential=[],
            urgency="routine",
            do_now=[],
            what_to_track=[],
            questions_for_doctor=[],
            citations=[{"label": e.title, "url": e.url} for e in evidence.evidence[:2]],
            disclaimer="Educational info, not a diagnosis.",
            assumptions=["Model output invalid; conservative fallback"],
        )


def run_triage_flow(query: str, profile: Optional[Dict[str, Any]], gemini_json: Dict[str, Any]) -> Dict[str, Any]:
    s = symptom_agent(query)
    c = context_agent(profile)
    evi = research_agent(query)
    plan = explanation_agent(s, c, evi, gemini_json)
    return {
        "symptom": s.model_dump(),
        "context": c.model_dump(),
        "evidence": evi.model_dump(),
        "explanation": plan.model_dump(),
    }
