"""Turn INSPIRE-HEP literature records into Paper dicts and sort them."""
import re

ME_ORCID = "0000-0002-2898-1256"
ME_INSPIRE_RECID = 1903474
ME_DISPLAY_NAME = "O. Gramaxo Freitas"
COLLAB_AUTHOR_THRESHOLD = 20


def format_name(full_name: str) -> str:
    """'Font, José A.' -> 'J. A. Font'. Names without a comma are returned unchanged."""
    if "," not in full_name:
        return full_name.strip()
    last, first = (s.strip() for s in full_name.split(",", 1))
    initials = []
    for part in first.split():
        # keep hyphenated given names as 'J.-P.'
        pieces = [p for p in part.split("-") if p]
        initials.append("-".join(p[0] + "." for p in pieces))
    return " ".join(initials + [last]) if initials else last


def _space_abbrev(title: str) -> str:
    # 'Phys.Rev.D' -> 'Phys. Rev. D'
    return re.sub(r"\.(?=[A-Za-z])", ". ", title)


def format_journal(pub_info: dict) -> str | None:
    title = pub_info.get("journal_title")
    if not title:
        return None
    out = _space_abbrev(title)
    if pub_info.get("journal_volume"):
        out += f" {pub_info['journal_volume']}"
    page = pub_info.get("artid") or pub_info.get("page_start")
    if page:
        out += f", {page}"
    return out


def _is_me(author: dict) -> bool:
    ref = (author.get("record") or {}).get("$ref", "")
    if ref.rstrip("/").endswith(f"/{ME_INSPIRE_RECID}"):
        return True
    for i in author.get("ids", []):
        if i.get("schema") == "ORCID" and i.get("value") == ME_ORCID:
            return True
    return "Gramaxo" in author.get("full_name", "")


def _main_pub_info(record: dict) -> dict:
    for info in record.get("publication_info", []):
        if info.get("material") != "erratum" and info.get("journal_title"):
            return info
    return {}


def normalize(record: dict) -> dict | None:
    if "article" not in record.get("document_type", []):
        return None
    authors = record.get("authors", [])
    me_index = next((i for i, a in enumerate(authors) if _is_me(a)), None)
    info = _main_pub_info(record)
    year = info.get("year") or int(str(record.get("earliest_date", "0"))[:4] or 0)
    collabs = record.get("collaborations", [])
    arxiv = record.get("arxiv_eprints", [])
    dois = record.get("dois", [])
    return {
        "id": f"inspire:{record['control_number']}",
        "title": record["titles"][0]["title"],
        "authors": [ME_DISPLAY_NAME if i == me_index else format_name(a.get("full_name", ""))
                    for i, a in enumerate(authors)],
        "me_index": me_index,
        "author_count": record.get("author_count", len(authors)),
        "collaboration": ", ".join(c["value"] for c in collabs) or None,
        "journal": format_journal(info),
        "year": int(year),
        "arxiv": arxiv[0]["value"] if arxiv else None,
        "doi": dois[0]["value"] if dois else None,
        "badge": None,
        "pin": False,
        "note": None,
        "code": None,
        "hidden": False,
    }


def classify(paper: dict) -> str:
    if paper.get("collaboration") or paper.get("author_count", 0) >= COLLAB_AUTHOR_THRESHOLD:
        return "collaboration"
    return "journal" if paper.get("journal") else "preprint"
