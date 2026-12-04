"""Fetch the author's literature records from INSPIRE-HEP and update the local cache safely."""
import json
import os
import tempfile
from pathlib import Path

import requests

from pubs.model import COLLAB_AUTHOR_THRESHOLD, _is_me

INSPIRE_URL = "https://inspirehep.net/api/literature"
AUTHORS_URL = "https://inspirehep.net/api/authors"
FIELDS = ",".join([
    "titles", "authors.full_name", "authors.ids", "authors.record", "author_count", "collaborations",
    "publication_info", "arxiv_eprints", "dois", "document_type", "earliest_date", "control_number",
])
PAGE_SIZE = 100
KEEP_AUTHORS = 10
TIMEOUT = 30


class FetchError(RuntimeError):
    pass


def _query_all(q: str, session) -> list[dict]:
    out, page = [], 1
    while True:
        params = {"q": q, "size": PAGE_SIZE, "page": page, "sort": "mostrecent", "fields": FIELDS}
        try:
            resp = session.get(INSPIRE_URL, params=params, timeout=TIMEOUT)
            resp.raise_for_status()
            data = resp.json()
            total = int(data["hits"]["total"])
            hits = [h["metadata"] for h in data["hits"]["hits"]]
        except (requests.RequestException, ValueError, KeyError, TypeError) as exc:
            raise FetchError(f"INSPIRE request failed: {exc}") from exc
        out += hits
        if not hits or len(out) >= total:
            return out
        page += 1


def find_author_recid(orcid: str, session) -> int | None:
    """INSPIRE author-profile record number for this ORCID, or None."""
    try:
        resp = session.get(AUTHORS_URL, params={"q": f"ids.value:{orcid}", "fields": "control_number"},
                           timeout=TIMEOUT)
        resp.raise_for_status()
        hits = resp.json()["hits"]["hits"]
        return hits[0]["metadata"]["control_number"] if hits else None
    except (requests.RequestException, ValueError, KeyError, TypeError, IndexError) as exc:
        raise FetchError(f"INSPIRE author lookup failed: {exc}") from exc


def slim_record(record: dict) -> dict:
    """Drop most names from collaboration-sized author lists (thousands of names that are never
    displayed), keeping the first few and the site owner, so the cache stays small."""
    authors = record.get("authors", [])
    count = record.get("author_count", len(authors))
    if count < COLLAB_AUTHOR_THRESHOLD or len(authors) <= KEEP_AUTHORS:
        return record
    kept = authors[:KEEP_AUTHORS] + [a for a in authors[KEEP_AUTHORS:] if _is_me(a)]
    return {**record, "authors": kept, "author_count": count}


def fetch_records(orcid: str, session) -> list[dict]:
    """All literature on the author's INSPIRE profile. The ORCID search alone only finds
    papers where the ORCID is attached to the author entry, which misses most of them."""
    recid = find_author_recid(orcid, session)
    if recid is not None:
        records = _query_all(f"authors.recid:{recid}", session)
        if records:
            return [slim_record(r) for r in records]
    return [slim_record(r) for r in _query_all(f"orcid:{orcid}", session)]


def update_cache(new: list[dict], cache_path: Path, min_ratio: float = 0.7, *, now: str) -> bool:
    cache_path = Path(cache_path)
    if not new:
        return False
    if cache_path.exists():
        try:
            old = json.loads(cache_path.read_text(encoding="utf-8")).get("hits", [])
        except ValueError:
            old = []
        if old and len(new) < min_ratio * len(old):
            return False
    payload = {"fetched_at": now, "hits": sorted(new, key=lambda r: r.get("control_number", 0))}
    text = json.dumps(payload, ensure_ascii=False, sort_keys=True, indent=1) + "\n"
    cache_path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=cache_path.parent, suffix=".tmp")
    with os.fdopen(fd, "w", encoding="utf-8") as fh:
        fh.write(text)
    os.replace(tmp, cache_path)
    return True
