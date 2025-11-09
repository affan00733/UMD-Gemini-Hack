import json, re, os
from typing import Any, Dict
import time

SCHEMA_KEYS_SYMPTOMS = {"normalized_symptoms","red_flags","vitals_requested","initial_triage_level","followup_questions","assumptions"}
SCHEMA_KEYS_EXPLANATION = {"differential","urgency","do_now","what_to_track","questions_for_doctor","citations","disclaimer"}
SCHEMA_KEYS_CONTEXT = {"demographics","conditions","medications","allergies","recent_vitals","context_warnings"}
SCHEMA_KEYS_CONTEXT_OPTIONAL = {"lifestyle","reproductive","recent_changes","history"}
SCHEMA_KEYS_EVIDENCE = {"evidence","coverage","limitations"}

# Match first JSON object block heuristically (across newlines)
JSON_BLOCK_RE = re.compile(r"\{.*\}", re.DOTALL)


def extract_first_json(text: str) -> Dict[str, Any]:
    """Attempt tolerant extraction of first JSON object in text."""
    candidates = JSON_BLOCK_RE.findall(text)
    for c in candidates:
        try:
            return json.loads(c)
        except Exception:
            continue
    raise ValueError("No valid JSON object found")


def enforce_schema(obj: Dict[str, Any], expected: set[str]) -> Dict[str, Any]:
    return {k: obj.get(k) for k in expected}


def parse_llm_json(raw: str, expected_keys: set[str]) -> Dict[str, Any]:
    raw = raw.strip()
    # direct parse first
    try:
        obj = json.loads(raw)
    except Exception:
        obj = extract_first_json(raw)
    obj = enforce_schema(obj, expected_keys)
    return obj


def debug_dump(prefix: str, raw: str):
    if os.getenv("SANARE_DEBUG"):
        print(f"[{prefix}] RAW LLM OUTPUT (len={len(raw)}):", raw[:400].replace("\n"," "))


def repair_json_str(raw: str) -> str:
    s = raw.strip()
    s = _strip_fences(s)
    # Remove trailing incomplete lines (cut after last full brace)
    last_close = s.rfind('}')
    if last_close != -1:
        s = s[:last_close+1]
    # Common fix: unescaped newlines inside strings cause premature termination; rely on lenient loads first.
    return s

FENCES = re.compile(r"```[a-zA-Z0-9_-]*\n([\s\S]*?)```")

def _strip_fences(text: str) -> str:
    m = FENCES.search(text)
    if m:
        return m.group(1).strip()
    return text

MAX_RETRIES = 3

BRACE_OPEN = '{'
BRACE_CLOSE = '}'

def balance_braces(s: str) -> str:
    opens = s.count(BRACE_OPEN)
    closes = s.count(BRACE_CLOSE)
    if closes < opens:
        s = s + (BRACE_CLOSE * (opens - closes))
    return s

# Balanced JSON cutter: trims to last position where braces/brackets fully balanced (ignoring braces inside strings)
def cut_to_balanced_json(text: str) -> str | None:
    s = _strip_fences(text)
    depth = 0
    in_str = False
    esc = False
    started = False
    last_ok = -1
    for i, ch in enumerate(s):
        if in_str:
            if esc:
                esc = False
            elif ch == "\\":
                esc = True
            elif ch == '"':
                in_str = False
            continue
        else:
            if ch == '"':
                in_str = True
                continue
            if ch in '{[':
                depth += 1
                started = True
            elif ch in '}]':
                depth -= 1 if depth > 0 else 0
            # Record last balanced index after at least one structure opened
            if started and depth == 0:
                last_ok = i
    if last_ok != -1:
        return s[: last_ok + 1]
    return None

def tolerant_parse(raw: str, expected_keys: set[str]) -> Dict[str, Any]:
    err = None
    for attempt in range(MAX_RETRIES):
        candidate = raw if attempt == 0 else repair_json_str(raw)
        candidate = balance_braces(candidate)
        try:
            obj = json.loads(candidate)
            return enforce_schema(obj, expected_keys)
        except Exception as e:
            err = e
            try:
                block = extract_first_json(candidate)
                return enforce_schema(block, expected_keys)
            except Exception:
                # Try balanced cutter
                trimmed = cut_to_balanced_json(candidate)
                if trimmed:
                    try:
                        obj2 = json.loads(trimmed)
                        return enforce_schema(obj2, expected_keys)
                    except Exception as e2:
                        err = e2
                else:
                    err = e
        time.sleep(0.05)
    raise ValueError(f"Parse failed after {MAX_RETRIES} attempts: {err}")
