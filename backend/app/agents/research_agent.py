from typing import Dict, Any, List
import json, os, re
import httpx
from bs4 import BeautifulSoup
from datetime import datetime, UTC
from ..llm import is_vertex_enabled, generate_json_strict
from ..util_json import tolerant_parse, SCHEMA_KEYS_EVIDENCE, debug_dump
from ..rag import query_index as rag_query, append_to_index as rag_append
from ..util_fewshot import load_examples_from_env

PUBMED_ESEARCH = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi"
PUBMED_EFETCH = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi"

SYSTEM_PROMPT = (
    "You are a Research Agent. Return ONLY a JSON object; no extra text. Keys: evidence(list of {source,id,title,snippet,url,accessed_at}), "
    "coverage({num_sources:int,pubmed:int,guidelines:int}), limitations(list of string).\n"
    "Policy: Prefer consumer-safe sources (Mayo, CDC, NIH) for action thresholds; PubMed for rationale. Do NOT invent dosing/treatments. Cite URLs and accessed_at."
)

HEADERS = {"User-Agent": "SanareBot/0.1 (+https://example.com)"}


def _pubmed_search(query: str, retmax: int = 5) -> List[Dict[str, str]]:
    params = {
        "db": "pubmed",
        "term": query,
        "retmax": str(retmax),
        "retmode": "json",
    }
    r = httpx.get(PUBMED_ESEARCH, params=params, headers=HEADERS, timeout=20)
    r.raise_for_status()
    data = r.json()
    ids = data.get("esearchresult", {}).get("idlist", [])
    if not ids:
        return []
    # Fetch details
    efetch_params = {
        "db": "pubmed",
        "id": ",".join(ids),
        "retmode": "xml",
    }
    rf = httpx.get(PUBMED_EFETCH, params=efetch_params, headers=HEADERS, timeout=20)
    rf.raise_for_status()
    soup = BeautifulSoup(rf.text, "xml")
    out: List[Dict[str, str]] = []
    for art in soup.find_all("PubmedArticle"):
        pmid = art.find("PMID").text if art.find("PMID") else None
        title = art.find("ArticleTitle").text if art.find("ArticleTitle") else None
        abstract = art.find("AbstractText").text if art.find("AbstractText") else ""
        if pmid and title:
            out.append({
                "source": "PubMed",
                "id": f"PMID:{pmid}",
                "title": title.strip(),
                "snippet": abstract.strip()[:500],
                "url": f"https://pubmed.ncbi.nlm.nih.gov/{pmid}/",
            })
    return out


def _fetch_page(url: str) -> Dict[str, str] | None:
    try:
        r = httpx.get(url, headers=HEADERS, timeout=20)
        r.raise_for_status()
        soup = BeautifulSoup(r.text, "html.parser")
        title = soup.title.text.strip() if soup.title else url
        # Simple snippet: first paragraph
        p = soup.find("p")
        snippet = p.get_text(strip=True) if p else ""
        return {"source": "Web", "id": url.split("/")[-1][:64], "title": title, "snippet": snippet[:500], "url": url}
    except Exception:
        return None


def _guideline_candidates(symptoms: Dict[str, Any], context: Dict[str, Any]) -> List[str]:
    # Very simple site queries; can be improved to use programmable search API
    key_terms = []
    for s in symptoms.get("normalized_symptoms", []):
        key_terms.append(s.get("name", ""))
        for m in s.get("modifiers", []) or []:
            key_terms.append(m)
    if not key_terms:
        key_terms = ["general symptoms guidance"]
    q = "+".join([re.sub(r"\s+","+", t) for t in key_terms if t])
    mayo = f"https://www.mayoclinic.org/search/search-results?q={q}"
    cdc  = f"https://www.cdc.gov/search/?query={q}"
    # For simplicity, we’ll fetch the landing page only; better: parse results and fetch top 1-3
    return [mayo, cdc]


def _dedupe_docs(docs: List[Dict[str, str]]) -> List[Dict[str, str]]:
    seen = set()
    out = []
    for d in docs:
        uid = d.get("url") or d.get("id") or d.get("title")
        if uid and uid not in seen:
            seen.add(uid)
            out.append(d)
    return out


def retrieve_evidence(symptoms: Dict[str, Any], context: Dict[str, Any]) -> Dict[str, Any]:
    accessed = datetime.now(UTC).isoformat()
    docs: List[Dict[str, str]] = []
    # PubMed
    try:
        demo = context.get("demographics", {}) or {}
        sex = demo.get("sex") or ""
        age = demo.get("age") or ""
        terms = []
        for s in symptoms.get("normalized_symptoms", []):
            terms.append(s.get("name", ""))
            for m in s.get("modifiers", []) or []:
                terms.append(m)
        q = " ".join([t for t in terms if t])
        if sex: q += f" {sex}"
        if age: q += f" age {age}"
        if q.strip():
            docs += _pubmed_search(q)
    except Exception:
        pass
    # Guidelines (Mayo/CDC)
    try:
        for url in _guideline_candidates(symptoms, context):
            page = _fetch_page(url)
            if page:
                page["source"] = "Guideline"
                page["accessed_at"] = accessed
                docs.append(page)
    except Exception:
        pass

    # After collecting PubMed + guideline candidates, blend with RAG index if present
    try:
        q_terms = []
        for s in symptoms.get("normalized_symptoms", []):
            q_terms.append(s.get("name", ""))
            for m in s.get("modifiers", []) or []:
                q_terms.append(m if isinstance(m, str) else m.get("name", ""))
        query_text = " ".join([t for t in q_terms if t]) or "general symptoms guidance"
        rag_hits = rag_query(query_text, top_k=3)
        if rag_hits:
            for h in rag_hits:
                h.setdefault("source", h.get("source", "RAG"))
                h.setdefault("accessed_at", accessed)
            docs.extend(rag_hits)
    except Exception:
        pass

    # Deduplicate across sources
    docs = _dedupe_docs(docs)

    # Opportunistically add fresh docs to the index for future queries
    try:
        rag_append(docs)
    except Exception:
        pass

    for d in docs:
        d.setdefault("accessed_at", accessed)

    if is_vertex_enabled():
        examples = load_examples_from_env("RESEARCH_FEWSHOT_PATH", max_items=5)
        raw = generate_json_strict(SYSTEM_PROMPT, json.dumps({"candidates": docs}), examples=examples)
        debug_dump("ResearchAgent", raw)
        try:
            out = tolerant_parse(raw, SCHEMA_KEYS_EVIDENCE)
            out["_engine"] = "vertex-gemini"
            out["_raw_len"] = len(raw)
            if os.getenv("SANARE_DEBUG"):
                out["_raw"] = raw[:1200]
            return out
        except Exception as e:
            return {k: ({} if k=="coverage" else []) for k in SCHEMA_KEYS_EVIDENCE} | {"_engine":"vertex-gemini","_parse_error":str(e),"_raw": raw[:1200]}
    return {k: ({} if k=="coverage" else []) for k in SCHEMA_KEYS_EVIDENCE} | {"_engine":"disabled"}
