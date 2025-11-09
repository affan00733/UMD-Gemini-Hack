import os, json
from typing import List, Dict, Optional
from functools import lru_cache

SUPPORTED_EXT = {".json", ".jsonl", ".ndjson"}


def _ext(path: str) -> str:
    i = path.rfind(".")
    return path[i:].lower() if i != -1 else ""


def _read_json(path: str) -> List[Dict[str, str]]:
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    if isinstance(data, dict):
        data = data.get("examples", [])
    if not isinstance(data, list):
        return []
    out: List[Dict[str, str]] = []
    for it in data:
        if not isinstance(it, dict):
            continue
        inp = it.get("input")
        outp = it.get("output")
        if isinstance(inp, str) and isinstance(outp, str):
            out.append({"input": inp, "output": outp})
    return out


def _read_jsonl(path: str) -> List[Dict[str, str]]:
    out: List[Dict[str, str]] = []
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                it = json.loads(line)
                inp = it.get("input")
                outp = it.get("output")
                if isinstance(inp, str) and isinstance(outp, str):
                    out.append({"input": inp, "output": outp})
            except Exception:
                continue
    return out


@lru_cache(maxsize=64)
def load_examples_from_path(path: str, max_items: int = 5) -> List[Dict[str, str]]:
    if not path:
        return []
    if not os.path.exists(path):
        return []
    ext = _ext(path)
    try:
        if ext == ".json":
            ex = _read_json(path)
        elif ext in {".jsonl", ".ndjson"}:
            ex = _read_jsonl(path)
        else:
            # attempt JSON parse fallback
            ex = _read_json(path)
        # de-dup and trim
        seen = set()
        uniq: List[Dict[str, str]] = []
        for it in ex:
            key = (it["input"][:200], it["output"][:200])
            if key in seen:
                continue
            seen.add(key)
            uniq.append(it)
        return uniq[: max(1, max_items)]
    except Exception:
        return []


def load_examples_from_env(env_var: str, max_items: int = 5) -> Optional[List[Dict[str, str]]]:
    path = os.getenv(env_var)
    if not path:
        return None
    examples = load_examples_from_path(path, max_items=max_items)
    return examples or None

