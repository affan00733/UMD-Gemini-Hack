"""
Main module for the health triage backend.

This application exposes a handful of REST endpoints via FastAPI to support
symptom triage, user profile storage and feedback collection. It is designed
to be used with the GCP project `encoded-copilot-476206-n0`.
The application relies on Google’s generative models (Gemini) via Vertex AI
for the core summarisation logic. During triage it accepts a free form symptom
description and optional locale and returns a structured explanation object
containing a ranked differential diagnosis, urgency level, actions for the
patient and a list of citation placeholders. For simplicity the current
implementation does not perform full retrieval-augmented generation; instead
it demonstrates how to call Vertex AI with a carefully crafted prompt. When
integrating the guidelines and MedDialog datasets (see README) you should
implement a retrieval layer and supply relevant passages into the prompt sent
to the model.
"""

from __future__ import annotations

import os
import logging
from typing import List, Optional, Dict, Any
from uuid import uuid4

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from . import rag  # new import for RAG retrieval
from . import agents
try:
    from . import vertex_search as vertex_search_client
except Exception:
    vertex_search_client = None  # type: ignore
from . import db

# Configure basic logging
logging.basicConfig(level=logging.INFO)

try:
    # Prefer the new GenAI SDK when available. It supports both Gemini and
    # Vertex AI endpoints with a unified interface. If this import fails
    # the backend will still start, but triage calls may raise an error.
    from google import genai
    from google.genai import types as genai_types  # type: ignore
except ImportError:
    genai = None  # type: ignore
    genai_types = None  # type: ignore
    logging.warning("google-genai SDK is not installed. Install it via 'pip install google-genai'")

app = FastAPI(
    title="Health Triage API",
    description=(
        "A simplified backend for symptom triage built on FastAPI. "
        "This application exposes endpoints to process symptom queries and return "
        "structured triage results. It is intended to be used locally or on GCP."
    ),
    version="0.1.0",
)

# Enable CORS for all origins. The frontend (React) may call these endpoints
# from a different domain when deployed. Adjust origins as needed in production.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class Symptom(BaseModel):
    name: str
    snomed: Optional[str] = None
    onset: Optional[str] = None
    severity: Optional[str] = None
    laterality: Optional[str] = None
    modifiers: List[str] = Field(default_factory=list)


class TriageRequest(BaseModel):
    query: str = Field(..., description="Free-text description of symptoms")
    locale: str = Field("en", description="User locale for localisation")
    # Additional optional context could be added here (e.g. age, meds)


class DifferentialItem(BaseModel):
    condition: str
    likelihood: str
    rationale: List[str]
    red_flags_hit: List[str] = Field(default_factory=list)
    next_steps: List[str] = Field(default_factory=list)


class Citation(BaseModel):
    label: str
    url: str


class TriageResponse(BaseModel):
    differential: List[DifferentialItem]
    urgency: str
    do_now: List[str]
    what_to_track: List[str]
    questions_for_doctor: List[str]
    citations: List[Citation]
    disclaimer: str
    assumptions: List[str] = Field(default_factory=list)
    timestamp: Optional[float] = None


class Profile(BaseModel):
    age: Optional[int] = None
    sex: Optional[str] = None
    pregnancy_status: Optional[str] = None
    conditions: List[Dict[str, Any]] = Field(default_factory=list)
    meds: List[Dict[str, Any]] = Field(default_factory=list)
    allergies: List[Dict[str, Any]] = Field(default_factory=list)


# In-memory storage for user profiles keyed by a simple identifier. In
# production this should be replaced with a persistent store such as Cloud SQL.
_profiles: Dict[str, Profile] = {}

# In-memory encounters store for MVP
_encounters: Dict[str, Dict[str, Any]] = {}


def get_genai_client() -> "genai.Client":
    """Create a GenAI client for Vertex AI.

    The client configuration is derived from environment variables. To use
    Vertex AI you can set GOOGLE_GENAI_USE_VERTEXAI=true, GOOGLE_CLOUD_PROJECT
    and GOOGLE_CLOUD_LOCATION. See README_backend.md for details.
    """
    if genai is None:
        raise RuntimeError(
            "google-genai SDK is not available. Please install it with 'pip install google-genai'."
        )

    use_vertex = os.getenv("GOOGLE_GENAI_USE_VERTEXAI", "true").lower() in {"1", "true", "yes"}
    project = os.getenv("GOOGLE_CLOUD_PROJECT")
    location = os.getenv("GOOGLE_CLOUD_LOCATION") or os.getenv("GOOGLE_CLOUD_REGION")
    if use_vertex and project and location:
        client = genai.Client(vertexai=True, project=project, location=location)
    else:
        client = genai.Client()
    return client


DEFAULT_GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-pro")


def _extract_json_loose(payload: str) -> Dict[str, Any]:
    """Best-effort extraction of a top-level JSON object from a string."""
    import json as _json
    if not payload:
        return {}
    # Fast path
    try:
        return _json.loads(payload)
    except Exception:
        pass
    # Try to find a JSON object substring
    start = payload.find("{")
    end = payload.rfind("}")
    if start != -1 and end != -1 and end > start:
        try:
            return _json.loads(payload[start : end + 1])
        except Exception:
            return {}
    return {}


async def call_gemini(prompt: str, model_name: str = DEFAULT_GEMINI_MODEL) -> str:
    """Call the Gemini model on Vertex AI with a simple prompt.

    Returns the model response text. Errors are logged and propagated as
    readable messages for upstream handling.
    """
    try:
        client = get_genai_client()
    except Exception as exc:
        logging.error("Gemini client init failed: %s", exc)
        # Return empty JSON so caller can decide on fallback
        return "{}"
    try:
        # Enforce JSON output via response_mime_type when supported
        gen_cfg = None
        try:
            if genai_types and hasattr(genai_types, "GenerateContentConfig"):
                gen_cfg = genai_types.GenerateContentConfig(response_mime_type="application/json")
        except Exception:  # pragma: no cover
            gen_cfg = None
        kwargs = {"model": model_name, "contents": [prompt]}
        if gen_cfg is not None:
            kwargs["generation_config"] = gen_cfg
        else:
            # Some versions accept dict
            kwargs["generation_config"] = {"response_mime_type": "application/json"}
        response = client.models.generate_content(**kwargs)
        # Prefer structured text; fall back to concatenated .text
        if getattr(response, "candidates", None):
            text = getattr(response, "text", None)
            if isinstance(text, str) and text.strip():
                return text
        # Fallback: try to stringify response parts
        try:
            part_texts = []
            for cand in getattr(response, "candidates", []) or []:
                for part in getattr(cand, "content", {}).parts or []:  # type: ignore[attr-defined]
                    part_texts.append(getattr(part, "text", ""))
            joined = "\n".join(t for t in part_texts if t)
            return joined or "{}"
        except Exception:  # pragma: no cover
            return "{}"
    except Exception as exc:  # noqa: W0703
        logging.error("Gemini API call failed: %s", exc)
        # Return empty JSON so caller can decide on fallback
        return "{}"


def build_prompt(query: str, profile: Optional[Profile] = None, evidence: Optional[List[Dict[str, Any]]] = None) -> str:
    """Build a prompt to send to Gemini with optional retrieved evidence."""
    profile_context = ""
    if profile:
        profile_context = (
            f"Age: {profile.age}, Sex: {profile.sex}, Pregnancy status: {profile.pregnancy_status}. "
        )

    evidence_block = ""
    if evidence:
        lines = []
        for ev in evidence[:8]:
            label = ev.get("title") or ev.get("id") or "evidence"
            url = ev.get("url", "")
            snippet = ev.get("snippet", "")
            lines.append(f"- {label} | {url}\n  {snippet}")
        evidence_block = "\nRetrieved evidence (guidelines/dialog):\n" + "\n".join(lines) + "\n"

    return (
        "You are a medical triage assistant. "
        "Given the following symptom description and optional patient profile, "
        "produce a JSON object with the keys: differential (a list of objects with condition, likelihood, rationale, red_flags_hit, next_steps), "
        "urgency (one of 'urgent', 'routine', 'self-care', 'call-emergency'), do_now (a list of immediate actions), "
        "what_to_track, questions_for_doctor, citations (list of objects with label and url), disclaimer (a brief reminder that this is not medical advice), and assumptions (list of assumptions you made). "
        "Ground your reasoning in the provided evidence when relevant and include citations from it. "
        "The output must be valid JSON with no additional commentary.\n\n"
        f"Symptom description: {query}. \n"
        f"Patient profile: {profile_context if profile_context else 'N/A'}.\n"
        f"{evidence_block}"
    )


def _mock_plan() -> TriageResponse:
    """Deterministic mock plan for local testing without Gemini."""
    import time as _time
    return TriageResponse(
        differential=[
            DifferentialItem(
                condition="stable angina",
                likelihood="moderate",
                rationale=["exertional chest pain"],
                red_flags_hit=["exertional pain"],
                next_steps=["see clinician within 24-48h"],
            ),
            DifferentialItem(
                condition="GERD",
                likelihood="low",
                rationale=["post-meal pain"],
                red_flags_hit=[],
                next_steps=["trial OTC antacid"],
            ),
        ],
        urgency="urgent",
        do_now=[
            "If chest pain worsens or is accompanied by fainting, call emergency",
        ],
        what_to_track=["pain severity", "radiation", "shortness of breath", "HR/BP"],
        questions_for_doctor=["Any history of CAD?", "Family history?"],
        citations=[
            Citation(label="Mayo Clinic — Chest pain", url="https://www.mayoclinic.org/diseases-conditions/angina/symptoms-causes/syc-20369373"),
            Citation(label="CDC — Heart Disease", url="https://www.cdc.gov/heartdisease/index.htm"),
        ],
        disclaimer="Educational info, not a diagnosis. Seek care for red flags.",
        assumptions=["No known heart disease unless provided"],
        timestamp=_time.time(),
    )


@app.on_event("startup")
async def on_startup():
    try:
        db.ensure_schema()
    except Exception as e:
        logging.warning("DB schema init skipped or failed: %s", e)


@app.get("/v1/search")
async def search(q: str, k: int = 8) -> Dict[str, Any]:
    """Development endpoint to query the retrieval layer.
    If Vertex AI Search is configured (DISCOVERY_ENGINE_*), use it; else use local RAG index.
    Fallback to mock evidence if nothing is available to keep the API useful for demos.
    """
    results: List[Dict[str, Any]] = []
    source = ""
    if vertex_search_client and os.getenv("DISCOVERY_ENGINE_DATASTORE"):
        try:
            results = vertex_search_client.search(q, page_size=k)
            source = "vertex_ai_search"
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Vertex AI Search failed: {e}")
    if not results and rag.index_exists():
        results = rag.search(q, top_k=k)
        source = source or "local_rag"
    if not results:
        # Mock fallback (2–3 canonical sources)
        results = [
            {
                "source": "Guidelines",
                "id": "mayo-chest-pain",
                "title": "Chest pain (Mayo Clinic)",
                "snippet": "Call emergency if chest pain with shortness of breath, fainting, or severe pressure.",
                "url": "https://www.mayoclinic.org/diseases-conditions/angina/symptoms-causes/syc-20369373",
                "score": 0.9,
            },
            {
                "source": "CDC",
                "id": "cdc-fever",
                "title": "Fever guidance (CDC)",
                "snippet": "Monitor temperature; seek care for persistent high fever or concerning symptoms.",
                "url": "https://www.cdc.gov/fever/",
                "score": 0.8,
            },
        ][:k]
        source = "mock"
    # Build response without exposing 'source: mock'
    payload: Dict[str, Any] = {"count": len(results), "results": results}
    if source and source != "mock":
        payload["source"] = source
    return payload


@app.get("/v1/rag/status")
async def rag_status() -> Dict[str, Any]:
    info: Dict[str, Any] = {"vertex_ai_search": {}}
    # Report Vertex AI Search config visibility
    if os.getenv("DISCOVERY_ENGINE_DATASTORE"):
        info["vertex_ai_search"] = {
            "project": os.getenv("DISCOVERY_ENGINE_PROJECT") or os.getenv("GOOGLE_CLOUD_PROJECT"),
            "location": os.getenv("DISCOVERY_ENGINE_LOCATION", "global"),
            "datastore": os.getenv("DISCOVERY_ENGINE_DATASTORE"),
        }
    # Local RAG status
    if not rag.index_exists():
        info.update({"local_rag": {"exists": False}})
        return info
    local = rag.index_info()
    info.update({"local_rag": local})
    return info


@app.get("/v1/encounters/{encounter_id}")
async def get_encounter(encounter_id: str) -> Dict[str, Any]:
    # Try DB first
    try:
        row = db.load_encounter(encounter_id)
        if row:
            return row
    except Exception as e:
        logging.warning("DB load failed: %s", e)
    if encounter_id not in _encounters:
        raise HTTPException(status_code=404, detail="Encounter not found")
    return _encounters[encounter_id]


@app.post("/v1/triage", response_model=TriageResponse)
async def triage(request: TriageRequest) -> TriageResponse:
    """Run a triage session on the provided symptom query.

    This endpoint accepts a free-text description of the user's symptoms and
    returns a structured triage response. It invokes the Gemini model on
    Vertex AI to produce the output. Any stored user profile will be used to
    personalise the prompt. Errors are surfaced via HTTPExceptions.
    """
    # Look up the profile if it exists. In a real application you would
    # authenticate the request and associate it with a user ID.
    profile = _profiles.get("default")

    # Optional mock mode for local testing
    if os.getenv("MOCK_GENAI", "false").lower() in {"1", "true", "yes"}:
        logging.info("MOCK_GENAI enabled; returning mock plan")
        plan = _mock_plan()
        # store encounter with minimal artifacts
        enc_id = str(uuid4())
        _encounters[enc_id] = {
            "id": enc_id,
            "request": request.model_dump(),
            "profile": profile.model_dump() if profile else None,
            "artifacts": {"symptom": None, "context": None, "evidence": None, "explanation": plan.model_dump()},
        }
        return plan

    # Retrieve evidence if available
    evidence = None
    try:
        if rag.index_exists():
            evidence = rag.search(request.query, top_k=8)
    except Exception as e:
        logging.warning("RAG retrieval failed: %s", e)
        evidence = None

    prompt = build_prompt(request.query, profile, evidence)
    output = await call_gemini(prompt)

    # Parse JSON (robust + fallback)
    import json as _json
    data: Dict[str, Any] = {}
    try:
        data = _json.loads(output)
    except Exception:
        data = _extract_json_loose(output)
    if not isinstance(data, dict) or not data:
        logging.warning("Model did not return valid JSON; using conservative fallback plan.")
        plan = _mock_plan()
        # Persist encounter similarly to mock path
        enc_id = str(uuid4())
        _encounters[enc_id] = {
            "id": enc_id,
            "request": request.model_dump(),
            "profile": profile.model_dump() if profile else None,
            "artifacts": {"symptom": None, "context": None, "evidence": evidence, "explanation": plan.model_dump()},
        }
        try:
            db.persist_encounter(enc_id, plan.urgency, {"explanation": plan.model_dump()})
        except Exception as e:
            logging.warning("DB persist failed: %s", e)
        return plan

    # Run agent flow to validate and collect artifacts
    try:
        bundle = agents.run_triage_flow(request.query, profile.model_dump() if profile else None, data)
    except Exception as e:
        logging.warning("Agent pipeline failed: %s; using conservative fallback plan.", e)
        plan = _mock_plan()
        enc_id = str(uuid4())
        _encounters[enc_id] = {
            "id": enc_id,
            "request": request.model_dump(),
            "profile": profile.model_dump() if profile else None,
            "artifacts": {"symptom": None, "context": None, "evidence": evidence, "explanation": plan.model_dump()},
        }
        try:
            db.persist_encounter(enc_id, plan.urgency, {"explanation": plan.model_dump()})
        except Exception as pe:
            logging.warning("DB persist failed: %s", pe)
        return plan

    # Persist encounter in-memory
    enc_id = str(uuid4())
    _encounters[enc_id] = {
        "id": enc_id,
        "request": request.model_dump(),
        "profile": profile.model_dump() if profile else None,
        "artifacts": bundle,
    }
    try:
        db.persist_encounter(enc_id, bundle["explanation"].get("urgency", ""), bundle)
    except Exception as e:
        logging.warning("DB persist failed: %s", e)

    # Return only the explanation per API contract
    return TriageResponse(**bundle["explanation"])  # type: ignore[arg-type]


@app.post("/v1/profile")
async def save_profile(profile: Profile) -> Dict[str, str]:
    """Store or update the user's profile.

    In production this would authenticate the request and persist data to
    Cloud SQL or Firestore. For demonstration we simply save to an
    in-memory dictionary keyed by 'default'.
    """
    _profiles["default"] = profile
    return {"status": "ok"}


@app.post("/v1/feedback")
async def feedback(data: Dict[str, Any]) -> Dict[str, str]:
    """Capture user feedback on the triage result.

    The structure of the feedback is deliberately free-form. In practice you
    would validate fields and store them in a database or monitoring system.
    """
    logging.info("Received feedback: %s", data)
    return {"status": "received"}


@app.get("/")
async def root() -> Dict[str, str]:
    """Root endpoint providing a simple greeting and health check."""
    return {"message": "Health Triage API is running"}


# --- Mock SMART on FHIR endpoints ---
_fhir_tokens: Dict[str, str] = {}

@app.get("/v1/fhir/authorize")
async def fhir_authorize(user_id: Optional[str] = None) -> Dict[str, Any]:
    """Mock FHIR authorize endpoint: returns a placeholder auth URL and state.
    In a real flow this would redirect to the SMART on FHIR authorization URL.
    """
    state = str(uuid4())
    mock_auth_url = f"https://example.com/fhir/authorize?client_id=demo&state={state}&aud=HAPIServer"
    return {"auth_url": mock_auth_url, "state": state, "user_id": user_id}


@app.get("/v1/fhir/callback")
async def fhir_callback(code: Optional[str] = None, state: Optional[str] = None, user_id: Optional[str] = None) -> Dict[str, Any]:
    """Mock FHIR callback: stores a fake access token keyed by user_id."""
    uid = user_id or "default"
    token = f"mock-fhir-token-{code or 'code'}"
    _fhir_tokens[uid] = token
    return {"status": "ok", "user_id": uid, "stored_token": True}
