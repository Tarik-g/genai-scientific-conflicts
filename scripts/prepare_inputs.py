"""Fetch original paper abstracts (not gold labels) for a fair prompting experiment.

The exact abstracts are saved to inputs/ so future runs reuse identical inputs.
Sources: arXiv abstracts and PubMed XML; Europe PMC is the PubMed fallback.
"""
from __future__ import annotations

import argparse
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import requests
from bs4 import BeautifulSoup

from common import PAIRS, ROOT, read_json

SESSION = requests.Session()
SESSION.headers.update({"User-Agent": "GenAI-Course-Assignment/1.0 (academic research; no bulk download)"})


def fetch_arxiv(arxiv_id: str) -> str:
    url = f"https://arxiv.org/abs/{arxiv_id}"
    response = SESSION.get(url, timeout=30)
    response.raise_for_status()
    soup = BeautifulSoup(response.text, "html.parser")
    abstract = soup.select_one("blockquote.abstract")
    if abstract is None:
        # Prefer arXiv Atom API if the landing-page structure has changed.
        url = f"https://export.arxiv.org/api/query?id_list={arxiv_id}"
        response = SESSION.get(url, timeout=30)
        response.raise_for_status()
        xml = ET.fromstring(response.text)
        summary = xml.find(".//{http://www.w3.org/2005/Atom}summary")
        if summary is None or not summary.text:
            raise ValueError("Could not find an arXiv abstract")
        return " ".join(summary.text.split())
    label = abstract.find(class_="descriptor")
    if label:
        label.decompose()
    return " ".join(abstract.get_text(" ", strip=True).split())


def fetch_pubmed(pubmed_id: str) -> str:
    # NCBI E-utilities XML avoids the bot-check page on the PubMed website.
    url = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi"
    try:
        response = SESSION.get(url, params={"db": "pubmed", "id": pubmed_id, "retmode": "xml"}, timeout=30)
        response.raise_for_status()
        root = ET.fromstring(response.content)
        parts = []
        for item in root.findall(".//Abstract/AbstractText"):
            value = " ".join("".join(item.itertext()).split())
            if value:
                label = item.attrib.get("Label")
                parts.append(f"{label}: {value}" if label else value)
        if parts:
            return " ".join(parts)
    except (requests.RequestException, ET.ParseError):
        pass

    # Public fallback; request the full record to include the abstract.
    url = "https://www.ebi.ac.uk/europepmc/webservices/rest/search"
    response = SESSION.get(url, params={"query": f"EXT_ID:{pubmed_id} AND SRC:MED", "format": "json", "resultType": "core"}, timeout=30)
    response.raise_for_status()
    results = response.json().get("resultList", {}).get("result", [])
    if not results or not results[0].get("abstractText"):
        raise ValueError(f"No accessible PubMed abstract for {pubmed_id}")
    return " ".join(BeautifulSoup(results[0]["abstractText"], "html.parser").get_text(" ", strip=True).split())


def main() -> int:
    parser = argparse.ArgumentParser(description="Fetch the six original paper abstracts")
    parser.add_argument("--force", action="store_true", help="Overwrite existing input files")
    args = parser.parse_args()

    sources = read_json(ROOT / "papers" / "sources.json")
    (ROOT / "inputs").mkdir(exist_ok=True)
    failed = False
    for pair in PAIRS:
        for side in ("paper_a", "paper_b"):
            dest = ROOT / "inputs" / f"{pair}_{side}.txt"
            if dest.exists() and not args.force:
                print(f"[SKIP] {dest.relative_to(ROOT)} already exists")
                continue
            source = sources[pair][side]
            try:
                if "arxiv_id" in source:
                    abstract = fetch_arxiv(source["arxiv_id"])
                else:
                    abstract = fetch_pubmed(source["pubmed_id"])
                if len(abstract.split()) < 35:
                    raise ValueError(f"Only {len(abstract.split())} words detected; review the source")
                dest.write_text(abstract + "\n", encoding="utf-8")
                print(f"[OK] {dest.relative_to(ROOT)}: {len(abstract.split())} words from {source['abstract_url']}")
            except Exception as exc:
                failed = True
                print(f"[ERROR] {pair} {side}: {exc}", file=sys.stderr)
                print(f"  Open {source['abstract_url']} and copy the original abstract into {dest.relative_to(ROOT)}", file=sys.stderr)
    print("\nAll inputs are abstracts from the corresponding papers. Do not add gold-label answers to inputs/.")
    return 1 if failed else 0

if __name__ == "__main__":
    raise SystemExit(main())
