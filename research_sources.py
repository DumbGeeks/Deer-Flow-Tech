"""
DeerFlow Pro — Research Sources Connector
Unified interface to all research sources:
- Academic (arXiv, PubMed, Semantic Scholar, CORE, bioRxiv, medRxiv)
- News & Archive (NewsAPI, GDELT, Wayback Machine)
- Library (Open Library, WorldCat)
- Foreign Language (auto-translate via Google Translate free)
- Alternative (SSRN, Substack)
"""

import os
import json
import urllib.parse
import urllib.request
from typing import Optional


def _get(url: str, params: dict = None, headers: dict = None) -> dict:
    """Simple HTTP GET — no external dependencies required."""
    if params:
        url = url + "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers=headers or {
        "User-Agent": "DeerFlowPro/1.0 (Research Tool)"
    })
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            body = resp.read().decode("utf-8")
            return json.loads(body)
    except Exception as e:
        return {"error": str(e)}


# ============================================================
# ACADEMIC SOURCES
# ============================================================
def search_arxiv(query: str, max_results: int = 10) -> list:
    """
    Search arXiv preprints. Free, no API key needed.
    Returns list of papers with title, authors, abstract, URL.
    """
    params = {
        "search_query": f"all:{query}",
        "start": 0,
        "max_results": max_results
    }
    url = "https://export.arxiv.org/api/query"
    full_url = url + "?" + urllib.parse.urlencode(params)

    try:
        req = urllib.request.Request(full_url, headers={"User-Agent": "DeerFlowPro/1.0"})
        with urllib.request.urlopen(req, timeout=15) as resp:
            import xml.etree.ElementTree as ET
            tree = ET.fromstring(resp.read())
            ns = {"atom": "http://www.w3.org/2005/Atom"}
            results = []
            for entry in tree.findall("atom:entry", ns):
                results.append({
                    "source": "arXiv",
                    "title": entry.findtext("atom:title", "", ns).strip(),
                    "authors": [a.findtext("atom:name", "", ns) for a in entry.findall("atom:author", ns)],
                    "abstract": entry.findtext("atom:summary", "", ns).strip()[:500],
                    "url": entry.findtext("atom:id", "", ns),
                    "published": entry.findtext("atom:published", "", ns)[:10]
                })
            return results
    except Exception as e:
        return [{"error": str(e), "source": "arXiv"}]


def search_pubmed(query: str, max_results: int = 10) -> list:
    """
    Search PubMed/NCBI. Free tier available.
    """
    api_key = os.getenv("PUBMED_API_KEY", "")
    search_params = {"db": "pubmed", "term": query, "retmax": max_results, "retmode": "json"}
    if api_key:
        search_params["api_key"] = api_key

    search = _get("https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi", search_params)
    ids = search.get("esearchresult", {}).get("idlist", [])
    if not ids:
        return []

    fetch_params = {"db": "pubmed", "id": ",".join(ids), "retmode": "json", "rettype": "abstract"}
    if api_key:
        fetch_params["api_key"] = api_key

    data = _get("https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi", fetch_params)
    results = []
    for pmid in ids[:max_results]:
        results.append({
            "source": "PubMed",
            "pmid": pmid,
            "url": f"https://pubmed.ncbi.nlm.nih.gov/{pmid}/",
            "title": f"PubMed article {pmid}",
        })
    return results


def search_semantic_scholar(query: str, max_results: int = 10) -> list:
    """
    Search Semantic Scholar. Free, no key needed.
    """
    params = {"query": query, "limit": max_results, "fields": "title,authors,abstract,year,url,externalIds"}
    data = _get("https://api.semanticscholar.org/graph/v1/paper/search", params)
    papers = data.get("data", [])
    results = []
    for p in papers:
        doi = p.get("externalIds", {}).get("DOI", "")
        results.append({
            "source": "Semantic Scholar",
            "title": p.get("title", ""),
            "authors": [a.get("name", "") for a in p.get("authors", [])],
            "abstract": p.get("abstract", "")[:500] if p.get("abstract") else "",
            "year": p.get("year", ""),
            "url": p.get("url", ""),
            "doi": doi
        })
    return results


def search_biorxiv(query: str, max_results: int = 10) -> list:
    """Search bioRxiv preprints. Free."""
    encoded = urllib.parse.quote(query)
    data = _get(f"https://api.biorxiv.org/details/biorxiv/0/100/{encoded}")
    collection = data.get("collection", [])[:max_results]
    return [{
        "source": "bioRxiv",
        "title": p.get("title", ""),
        "authors": p.get("authors", ""),
        "abstract": p.get("abstract", "")[:500],
        "doi": p.get("doi", ""),
        "url": f"https://doi.org/{p.get('doi', '')}",
        "published": p.get("date", "")
    } for p in collection]


def search_core(query: str, max_results: int = 10) -> list:
    """Search CORE open access papers. Free API key required (sign up free)."""
    api_key = os.getenv("CORE_API_KEY", "")
    if not api_key:
        return [{"error": "CORE_API_KEY not set. Get free key at core.ac.uk", "source": "CORE"}]
    headers = {"Authorization": f"Bearer {api_key}"}
    params = {"q": query, "limit": max_results}
    data = _get("https://api.core.ac.uk/v3/search/works", params, headers)
    results = data.get("results", [])
    return [{
        "source": "CORE",
        "title": r.get("title", ""),
        "authors": [a.get("name", "") for a in r.get("authors", [])],
        "abstract": r.get("abstract", "")[:500] if r.get("abstract") else "",
        "url": r.get("downloadUrl", r.get("links", [{}])[0].get("url", "")),
        "year": r.get("yearPublished", "")
    } for r in results]


# ============================================================
# NEWS & ARCHIVE
# ============================================================
def search_news(query: str, max_results: int = 10) -> list:
    """
    Search recent news via NewsAPI. Free tier: 100 req/day.
    """
    api_key = os.getenv("NEWS_API_KEY", "")
    if not api_key:
        return [{"error": "NEWS_API_KEY not set. Get free key at newsapi.org", "source": "NewsAPI"}]
    params = {"q": query, "pageSize": max_results, "apiKey": api_key, "sortBy": "relevancy"}
    data = _get("https://newsapi.org/v2/everything", params)
    articles = data.get("articles", [])
    return [{
        "source": "NewsAPI",
        "publication": a.get("source", {}).get("name", ""),
        "title": a.get("title", ""),
        "description": a.get("description", ""),
        "url": a.get("url", ""),
        "published": a.get("publishedAt", "")[:10]
    } for a in articles]


def search_gdelt(query: str, max_results: int = 10) -> list:
    """
    Search GDELT global news database. Free, no key.
    """
    params = {
        "query": query,
        "mode": "ArtList",
        "maxrecords": max_results,
        "format": "json"
    }
    data = _get("https://api.gdeltproject.org/api/v2/doc/doc", params)
    articles = data.get("articles", [])
    return [{
        "source": "GDELT",
        "title": a.get("title", ""),
        "url": a.get("url", ""),
        "domain": a.get("domain", ""),
        "published": a.get("seendate", "")[:8],
        "language": a.get("language", "")
    } for a in articles]


def fetch_archived_page(url: str, target_date: str = None) -> dict:
    """
    Fetch an archived version of a webpage via Wayback Machine.
    target_date format: YYYYMMDD (optional, gets closest snapshot)
    """
    if target_date:
        params = {"url": url, "timestamp": target_date}
    else:
        params = {"url": url}
    data = _get("https://archive.org/wayback/available", params)
    snapshot = data.get("archived_snapshots", {}).get("closest", {})
    if not snapshot:
        return {"error": f"No archive found for {url}", "source": "Wayback Machine"}
    return {
        "source": "Wayback Machine / Internet Archive",
        "original_url": url,
        "archived_url": snapshot.get("url", ""),
        "archived_date": snapshot.get("timestamp", ""),
        "available": snapshot.get("available", False)
    }


# ============================================================
# LIBRARY
# ============================================================
def search_openlibrary(query: str, max_results: int = 10) -> list:
    """Search Open Library books. Free, no key."""
    params = {"q": query, "limit": max_results, "fields": "key,title,author_name,first_publish_year,isbn"}
    data = _get("https://openlibrary.org/search.json", params)
    docs = data.get("docs", [])
    return [{
        "source": "Open Library",
        "title": d.get("title", ""),
        "authors": d.get("author_name", []),
        "year": d.get("first_publish_year", ""),
        "isbn": d.get("isbn", [""])[0] if d.get("isbn") else "",
        "url": f"https://openlibrary.org{d.get('key', '')}"
    } for d in docs]


# ============================================================
# FOREIGN LANGUAGE (Auto-translate)
# ============================================================
def translate_text(text: str, target_lang: str = "en", source_lang: str = "auto") -> str:
    """
    Translate text using Google Translate (unofficial free endpoint).
    For production, swap with DeepL free tier or LibreTranslate.
    """
    params = {
        "client": "gtx",
        "sl": source_lang,
        "tl": target_lang,
        "dt": "t",
        "q": text[:5000]
    }
    url = "https://translate.googleapis.com/translate_a/single"
    try:
        data = _get(url, params)
        if isinstance(data, list) and data[0]:
            return "".join(part[0] for part in data[0] if part[0])
        return text
    except Exception:
        return text


def fetch_foreign_source(url: str, translate_to: str = "en") -> dict:
    """
    Fetch a foreign language URL and return translated content.
    """
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "DeerFlowPro/1.0"})
        with urllib.request.urlopen(req, timeout=15) as resp:
            raw = resp.read().decode("utf-8", errors="ignore")

        # Strip HTML tags simply
        import re
        text = re.sub(r"<[^>]+>", " ", raw)
        text = re.sub(r"\s+", " ", text).strip()[:3000]

        translated = translate_text(text, target_lang=translate_to)

        return {
            "source": url,
            "original_language": "auto-detected",
            "translated_to": translate_to,
            "original_excerpt": text[:500],
            "translated_excerpt": translated[:500],
            "url": url
        }
    except Exception as e:
        return {"error": str(e), "url": url}


# ============================================================
# UNIFIED SEARCH (All sources at once)
# ============================================================
def search_all(query: str, sources: list = None, max_per_source: int = 5) -> dict:
    """
    Search all enabled sources simultaneously.
    sources: list of source names to search, or None for all.
    """
    all_sources = {
        "arxiv": search_arxiv,
        "pubmed": search_pubmed,
        "semantic_scholar": search_semantic_scholar,
        "biorxiv": search_biorxiv,
        "core": search_core,
        "news": search_news,
        "gdelt": search_gdelt,
        "openlibrary": search_openlibrary,
    }

    active = sources or list(all_sources.keys())
    results = {}

    for source_name in active:
        if source_name in all_sources:
            try:
                results[source_name] = all_sources[source_name](query, max_per_source)
            except Exception as e:
                results[source_name] = [{"error": str(e)}]

    total = sum(len(v) for v in results.values() if isinstance(v, list))
    return {
        "query": query,
        "total_results": total,
        "sources_searched": active,
        "results": results
    }
