"""Hand-edited extra papers and per-paper overrides (data/publications-manual.yml)."""
import re
from pathlib import Path

import yaml

OVERRIDE_KEYS = ("badge", "pin", "note", "code", "hidden", "journal")


def load_manual(path: Path) -> dict:
    if not Path(path).exists():
        return {"extra": [], "overrides": []}
    data = yaml.safe_load(Path(path).read_text(encoding="utf-8")) or {}
    return {"extra": data.get("extra") or [], "overrides": data.get("overrides") or []}


def _norm(value) -> str | None:
    return str(value).strip().lower() if value else None


def _slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:60]


def _extra_to_paper(entry: dict) -> dict:
    authors = list(entry.get("authors", []))
    me_index = next((i for i, a in enumerate(authors) if "Gramaxo" in a), None)
    doi = entry.get("doi")
    return {
        "id": f"manual:{doi or _slug(entry['title'])}",
        "title": entry["title"],
        "authors": authors,
        "me_index": me_index,
        "author_count": len(authors),
        "collaboration": entry.get("collaboration"),
        "journal": entry.get("journal"),
        "year": int(entry["year"]),
        "arxiv": entry.get("arxiv"),
        "doi": doi,
        "badge": entry.get("badge"),
        "pin": bool(entry.get("pin", False)),
        "note": entry.get("note"),
        "code": entry.get("code"),
        "hidden": bool(entry.get("hidden", False)),
    }


def _matches(paper: dict, match: dict) -> bool:
    return any(
        _norm(match.get(k)) is not None and _norm(match.get(k)) == _norm(paper.get(k))
        for k in ("doi", "arxiv", "id")
    )


def merge(papers: list[dict], manual: dict) -> list[dict]:
    known = {_norm(p.get(k)) for p in papers for k in ("doi", "arxiv")} - {None}
    out = [dict(p) for p in papers]
    for entry in manual.get("extra", []):
        if {_norm(entry.get("doi")), _norm(entry.get("arxiv"))} & known:
            continue
        out.append(_extra_to_paper(entry))
    for ov in manual.get("overrides", []):
        for p in out:
            if _matches(p, ov.get("match") or {}):
                p.update({k: ov[k] for k in OVERRIDE_KEYS if k in ov})
    return [p for p in out if not p.get("hidden")]
