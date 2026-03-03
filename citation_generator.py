"""
DeerFlow Pro — Citation Generator
Automatically generates properly formatted citations from URLs and metadata.
Supports APA, MLA, and IEEE formats.
"""

import re
from datetime import date
from dataclasses import dataclass, field
from typing import Optional
from urllib.parse import urlparse

try:
    import requests
    from bs4 import BeautifulSoup
    HAS_DEPS = True
except ImportError:
    HAS_DEPS = False


@dataclass
class CitationData:
    url: str
    title: str = "Unknown Title"
    authors: list = field(default_factory=list)
    publication: str = ""
    pub_date: str = ""
    doi: str = ""
    journal: str = ""
    volume: str = ""
    issue: str = ""
    pages: str = ""
    accessed_date: str = field(default_factory=lambda: str(date.today()))
    source_type: str = "webpage"  # webpage, journal, news, preprint, book


def extract_metadata(url: str) -> CitationData:
    """Scrape a URL and extract citation metadata from meta tags."""
    data = CitationData(url=url)
    domain = urlparse(url).netloc.lower()

    # Detect source type from domain
    if any(d in domain for d in ["arxiv.org", "biorxiv.org", "medrxiv.org", "ssrn.com"]):
        data.source_type = "preprint"
    elif any(d in domain for d in ["pubmed", "ncbi.nlm.nih.gov"]):
        data.source_type = "journal"
    elif any(d in domain for d in ["archive.org"]):
        data.source_type = "archive"
    elif any(d in domain for d in ["reuters", "bbc", "apnews", "npr.org", "nytimes"]):
        data.source_type = "news"

    if not HAS_DEPS:
        data.publication = domain
        return data

    try:
        headers = {"User-Agent": "DeerFlowPro/1.0 (Citation Generator)"}
        resp = requests.get(url, timeout=10, headers=headers)
        soup = BeautifulSoup(resp.text, "html.parser")

        # Title
        og_title = soup.find("meta", property="og:title")
        if og_title:
            data.title = og_title.get("content", "")
        elif soup.title:
            data.title = soup.title.string or ""

        # Authors
        author_meta = soup.find("meta", {"name": "author"})
        if author_meta:
            data.authors = [a.strip() for a in author_meta.get("content", "").split(",")]

        # Multiple authors (scholarly)
        citation_authors = soup.find_all("meta", {"name": "citation_author"})
        if citation_authors:
            data.authors = [a.get("content", "") for a in citation_authors]

        # Publication date
        pub_date = (
            soup.find("meta", property="article:published_time") or
            soup.find("meta", {"name": "citation_date"}) or
            soup.find("meta", {"name": "DC.date"})
        )
        if pub_date:
            raw = pub_date.get("content", "")
            data.pub_date = raw[:10] if raw else str(date.today())

        # Journal / publication name
        og_site = soup.find("meta", property="og:site_name")
        journal_meta = soup.find("meta", {"name": "citation_journal_title"})
        if journal_meta:
            data.journal = journal_meta.get("content", "")
        elif og_site:
            data.publication = og_site.get("content", "")
        else:
            data.publication = domain

        # DOI
        doi_meta = soup.find("meta", {"name": "citation_doi"})
        if doi_meta:
            data.doi = doi_meta.get("content", "")

        # Volume / Issue / Pages
        vol = soup.find("meta", {"name": "citation_volume"})
        iss = soup.find("meta", {"name": "citation_issue"})
        pg = soup.find("meta", {"name": "citation_firstpage"})
        pg_last = soup.find("meta", {"name": "citation_lastpage"})

        if vol:
            data.volume = vol.get("content", "")
        if iss:
            data.issue = iss.get("content", "")
        if pg:
            first = pg.get("content", "")
            last = pg_last.get("content", "") if pg_last else ""
            data.pages = f"{first}–{last}" if last else first

    except Exception as e:
        data.publication = domain

    return data


def _format_authors_apa(authors: list) -> str:
    """Format author list in APA style."""
    if not authors:
        return "Unknown Author"
    formatted = []
    for author in authors:
        parts = author.strip().split()
        if len(parts) >= 2:
            last = parts[-1]
            initials = ". ".join(p[0] for p in parts[:-1]) + "."
            formatted.append(f"{last}, {initials}")
        else:
            formatted.append(author)
    if len(formatted) == 1:
        return formatted[0]
    elif len(formatted) <= 7:
        return ", ".join(formatted[:-1]) + f", & {formatted[-1]}"
    else:
        return ", ".join(formatted[:6]) + ", . . . " + formatted[-1]


def _format_authors_mla(authors: list) -> str:
    """Format author list in MLA style."""
    if not authors:
        return "Unknown Author"
    if len(authors) == 1:
        parts = authors[0].strip().split()
        if len(parts) >= 2:
            return f"{parts[-1]}, {' '.join(parts[:-1])}"
        return authors[0]
    elif len(authors) == 2:
        first = authors[0].strip().split()
        first_fmt = f"{first[-1]}, {' '.join(first[:-1])}" if len(first) >= 2 else authors[0]
        return f"{first_fmt}, and {authors[1]}"
    else:
        first = authors[0].strip().split()
        first_fmt = f"{first[-1]}, {' '.join(first[:-1])}" if len(first) >= 2 else authors[0]
        return f"{first_fmt}, et al."


def _format_authors_ieee(authors: list) -> str:
    """Format author list in IEEE style."""
    if not authors:
        return "Unknown Author"
    formatted = []
    for author in authors:
        parts = author.strip().split()
        if len(parts) >= 2:
            initials = ". ".join(p[0] for p in parts[:-1]) + "."
            formatted.append(f"{initials} {parts[-1]}")
        else:
            formatted.append(author)
    return ", ".join(formatted)


def generate_citation(data: CitationData, style: str = "APA") -> str:
    """Generate a formatted citation from CitationData."""
    style = style.upper()
    year = data.pub_date[:4] if data.pub_date else "n.d."
    pub = data.journal or data.publication or urlparse(data.url).netloc

    if style == "APA":
        authors = _format_authors_apa(data.authors)
        base = f"{authors} ({year}). {data.title}."
        if data.source_type == "journal" and data.journal:
            base += f" *{data.journal}*"
            if data.volume:
                base += f", *{data.volume}*"
            if data.issue:
                base += f"({data.issue})"
            if data.pages:
                base += f", {data.pages}"
            base += "."
        elif data.source_type in ("preprint", "webpage", "news", "archive"):
            base += f" {pub}."
        if data.doi:
            base += f" https://doi.org/{data.doi}"
        else:
            base += f" {data.url}"
        return base

    elif style == "MLA":
        authors = _format_authors_mla(data.authors)
        base = f'{authors}. "{data.title}."'
        if data.journal:
            base += f" *{data.journal}*,"
        elif pub:
            base += f" *{pub}*,"
        if data.volume:
            base += f" vol. {data.volume},"
        if data.issue:
            base += f" no. {data.issue},"
        if year != "n.d.":
            base += f" {year},"
        if data.pages:
            base += f" pp. {data.pages}."
        base += f" {data.url}."
        return base

    elif style == "IEEE":
        authors = _format_authors_ieee(data.authors)
        base = f'{authors}, "{data.title},"'
        if data.journal:
            base += f" *{data.journal}*,"
        elif pub:
            base += f" *{pub}*,"
        if data.volume:
            base += f" vol. {data.volume},"
        if data.issue:
            base += f" no. {data.issue},"
        if data.pages:
            base += f" pp. {data.pages},"
        if year != "n.d.":
            base += f" {year}."
        if data.doi:
            base += f" doi: {data.doi}."
        else:
            base += f" [Online]. Available: {data.url}"
        return base

    else:
        raise ValueError(f"Unknown citation style: {style}. Use APA, MLA, or IEEE.")


def cite_url(url: str, style: str = "APA") -> str:
    """
    Main entry point: fetch a URL and return a formatted citation.
    Used by DeerFlow agents as a tool.
    """
    data = extract_metadata(url)
    return generate_citation(data, style)


def cite_manual(
    title: str,
    url: str,
    authors: list = None,
    pub_date: str = "",
    publication: str = "",
    doi: str = "",
    style: str = "APA"
) -> str:
    """Manually create a citation when metadata can't be scraped."""
    data = CitationData(
        url=url,
        title=title,
        authors=authors or [],
        pub_date=pub_date or str(date.today()),
        publication=publication,
        doi=doi
    )
    return generate_citation(data, style)


def build_reference_list(citations: list, style: str = "APA") -> str:
    """
    Build a formatted reference list from a list of citation strings.
    Adds numbering for IEEE, alphabetical sorting for APA/MLA.
    """
    if style.upper() == "IEEE":
        numbered = [f"[{i+1}] {c}" for i, c in enumerate(citations)]
        return "## References\n\n" + "\n\n".join(numbered)
    else:
        sorted_cits = sorted(citations)
        return "## References\n\n" + "\n\n".join(sorted_cits)
