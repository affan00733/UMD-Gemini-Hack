"""
PubMed E-utilities retrieval helpers using ESearch and EFetch.
"""
from __future__ import annotations

import httpx
from typing import List, Dict, Any
import logging

LOGGER = logging.getLogger(__name__)
BASE = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils"


async def esearch(term: str, retmax: int = 5) -> List[str]:
    params = {
        "db": "pubmed",
        "term": term,
        "retmode": "json",
        "retmax": str(retmax),
        "sort": "relevance",
    }
    async with httpx.AsyncClient(timeout=20.0) as client:
        r = await client.get(f"{BASE}/esearch.fcgi", params=params)
        r.raise_for_status()
        data = r.json()
        ids = data.get("esearchresult", {}).get("idlist", [])
        return ids


async def efetch(pmids: List[str]) -> List[Dict[str, Any]]:
    if not pmids:
        return []
    params = {
        "db": "pubmed",
        "id": ",".join(pmids),
        "retmode": "json",
        "rettype": "abstract",
    }
    async with httpx.AsyncClient(timeout=30.0) as client:
        r = await client.get(f"{BASE}/efetch.fcgi", params=params)
        r.raise_for_status()
        # EFetch JSON is not always structured; fallback to text
        try:
            data = r.json()
            # Simplify into title + snippet per PMID if possible
            results: List[Dict[str, Any]] = []
            for i, pmid in enumerate(pmids):
                results.append({
                    "source": "PubMed",
                    "id": f"PMID:{pmid}",
                    "title": f"PubMed article {pmid}",
                    "snippet": "",
                    "url": f"https://pubmed.ncbi.nlm.nih.gov/{pmid}/",
                })
            return results
        except Exception:
            text = r.text
            results = []
            for pmid in pmids:
                results.append({
                    "source": "PubMed",
                    "id": f"PMID:{pmid}",
                    "title": f"PubMed article {pmid}",
                    "snippet": text[:500],
                    "url": f"https://pubmed.ncbi.nlm.nih.gov/{pmid}/",
                })
            return results


async def search(term: str, retmax: int = 5) -> List[Dict[str, Any]]:
    try:
        ids = await esearch(term, retmax=retmax)
        return await efetch(ids)
    except Exception as e:
        LOGGER.warning("PubMed retrieval failed: %s", e)
        return []

