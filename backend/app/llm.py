import os, re
from typing import Optional, List, Dict
import vertexai
from vertexai.generative_models import GenerativeModel

_MODEL_CACHE: Optional[GenerativeModel] = None

_MODEL_NAMES_FALLBACK = [
    os.getenv("VERTEX_GEMINI_MODEL", "gemini-2.5-pro"),
    "gemini-2.0-pro-exp",  # hypothetical experimental
    "gemini-1.5-flash-002",
    "gemini-1.5-pro-002",
]


def is_vertex_enabled() -> bool:
    return os.getenv("USE_VERTEX_GEMINI", "true").lower() in ("1","true","yes")


def _init_vertex() -> GenerativeModel:
    global _MODEL_CACHE
    if _MODEL_CACHE is not None:
        return _MODEL_CACHE
    project = os.getenv("GCP_PROJECT") or os.getenv("GCLOUD_PROJECT")
    location = os.getenv("VERTEX_LOCATION", "us-central1")
    if not project:
        raise RuntimeError("GCP_PROJECT/GCLOUD_PROJECT not set for Vertex AI")
    vertexai.init(project=project, location=location)
    last_err = None
    for name in _MODEL_NAMES_FALLBACK:
        try:
            _MODEL_CACHE = GenerativeModel(name)
            if os.getenv("SANARE_DEBUG"):
                print(f"[LLM] Using model: {name}")
            return _MODEL_CACHE
        except Exception as e:
            last_err = e
            if os.getenv("SANARE_DEBUG"):
                print(f"[LLM] Model init failed for {name}: {e}")
    raise RuntimeError(f"Unable to initialize any Vertex Gemini model: {last_err}")


def _strip_code_fences(text: str) -> str:
    t = text.strip()
    if t.startswith("```"):
        # remove leading code fence language, capture inner
        m = re.match(r"```[a-zA-Z0-9_-]*\n([\s\S]*?)```", t)
        if m:
            return m.group(1).strip()
        # fallback: strip first/last fences
        if t.endswith("```"):
            return t.split("\n", 1)[-1].rsplit("```", 1)[0].strip()
    return t


def _format_examples(examples: List[Dict[str, str]]) -> str:
    # Each example: {input: <json string or text>, output: <json string>}
    # Constrain length to avoid token overflow.
    parts = []
    for ex in examples[:5]:  # cap at 5 few-shots
        inp = ex.get("input", "").strip()
        out = ex.get("output", "{}").strip()
        if len(inp) > 1200: inp = inp[:1200] + "..."
        if len(out) > 2000: out = out[:2000] + "..."
        parts.append(f"EXAMPLE_INPUT:\n{inp}\nEXAMPLE_OUTPUT:\n{out}\n---")
    return "\n".join(parts)


def generate_raw(system_prompt: str, user_prompt: str) -> str:
    model = _init_vertex()
    merged = system_prompt + "\nINPUT:\n" + user_prompt
    content = [
        {"role":"user","parts":[{"text":merged}]},
    ]
    resp = model.generate_content(
        content,
        generation_config={
            "temperature":0.2,
            "top_p":0.9,
            "response_mime_type":"text/plain",
            "max_output_tokens":2048,
        },
    )
    return resp.text or ""


def generate_json_strict(system_prompt: str, user_prompt: str, temperature: float = 0.1, max_tokens: int = 4096, examples: Optional[List[Dict[str,str]]] = None) -> str:
    model = _init_vertex()
    examples_block = _format_examples(examples) + "\n" if examples else ""
    merged = system_prompt + "\n" + examples_block + "INPUT:\n" + user_prompt + "\nReturn ONLY valid minified JSON. END WITH VALID JSON ONLY."
    content = [
        {"role":"user","parts":[{"text":merged}]},
    ]
    resp = model.generate_content(
        content,
        generation_config={
            "temperature":temperature,
            "top_p":0.8,
            "response_mime_type":"application/json",
            "max_output_tokens":max_tokens,
        },
    )
    return resp.text or "{}"
