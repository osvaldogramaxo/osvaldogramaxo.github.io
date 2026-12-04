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


def _norm(value, kind: str = "") -> str | None:
    """Normalise identifiers so common spellings compare equal:
    arXiv:2609.03025v2 -> 2609.03025, https://doi.org/10.X/Y -> 10.x/y, 123 -> inspire:123."""
    if value is None or str(value).strip() == "":
        return None
    v = str(value).strip().lower()
    if kind == "doi":
        v = re.sub(r"^(https?://(dx\.)?doi\.org/|doi:)", "", v)
    elif kind == "arxiv":
        v = re.sub(r"^(https?://arxiv\.org/abs/|arxiv:)", "", v)
        v = re.sub(r"v\d+$", "", v)
    elif kind == "id" and v.isdigit():
        v = f"inspire:{v}"
    return v


def _slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:60]


def _extra_to_paper(entry: dict) -> dict:
    authors = entry.get("authors", [])
    if isinstance(authors, str):
        authors = [a.strip() for a in authors.split(",") if a.strip()]
    authors = list(authors)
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
    match = dict(match)
    if "inspire" in match:
        match.setdefault("id", match.pop("inspire"))
    for k in ("doi", "arxiv", "id"):
        want = _norm(match.get(k), k)
        if want is not None and want == _norm(paper.get(k), k):
            return True
    return False


def unmatched_overrides(papers: list[dict], manual: dict) -> list[dict]:
    """The `match` of every override that fits no paper (likely a typo)."""
    return [ov.get("match") or {} for ov in manual.get("overrides", [])
            if not any(_matches(p, ov.get("match") or {}) for p in papers)]


def merge(papers: list[dict], manual: dict) -> list[dict]:
    known = {_norm(p.get(k), k) for p in papers for k in ("doi", "arxiv")} - {None}
    out = [dict(p) for p in papers]
    for entry in manual.get("extra", []):
        if {_norm(entry.get("doi"), "doi"), _norm(entry.get("arxiv"), "arxiv")} & known:
            continue
        out.append(_extra_to_paper(entry))
    for ov in manual.get("overrides", []):
        for p in out:
            if _matches(p, ov.get("match") or {}):
                p.update({k: ov[k] for k in OVERRIDE_KEYS if k in ov})
    return [p for p in out if not p.get("hidden")]
