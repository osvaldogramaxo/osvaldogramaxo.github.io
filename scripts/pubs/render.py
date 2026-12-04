"""Render Paper dicts as the Quarto Markdown of the Publications page."""
import re
from datetime import datetime

from pubs.model import classify

MAX_AUTHORS = 8
SHOW_WHEN_TRUNCATED = 3
TABS = (("journal", "Journal papers"), ("preprint", "Preprints"), ("collaboration", "Collaboration papers"))

_MATH = re.compile(r"(\$[^$]+\$)")
_SPECIAL = re.compile(r"([\\_*\[\]`^~@#])")


def escape_md(text: str) -> str:
    """Escape Markdown/Pandoc specials and HTML outside $...$ math spans."""
    parts = _MATH.split(text)
    out = []
    for i, part in enumerate(parts):
        if i % 2 == 1:  # math span
            out.append(part)
            continue
        part = part.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        out.append(_SPECIAL.sub(r"\\\1", part))
    return "".join(out)


def _name(paper: dict, i: int) -> str:
    # keep each name on one line: non-breaking spaces and hyphens
    name = escape_md(paper["authors"][i]).replace(" ", "\u00a0").replace("-", "\u2011")
    return f"[{name}]{{.pub-me}}" if i == paper.get("me_index") else name


def format_authors(paper: dict) -> str:
    collab = paper.get("collaboration")
    if collab:
        suffix = "Collaborations" if "," in collab else "Collaboration"
        return f"{escape_md(collab)} {suffix}"
    authors = paper["authors"]
    count = max(paper.get("author_count") or 0, len(authors))
    if count <= MAX_AUTHORS:
        return ", ".join(_name(paper, i) for i in range(len(authors)))
    shown = ", ".join(_name(paper, i) for i in range(min(SHOW_WHEN_TRUNCATED, len(authors))))
    me = paper.get("me_index")
    if me is not None and me >= SHOW_WHEN_TRUNCATED:
        shown += f", …, {_name(paper, me)}"
    return f"{shown}, et al."


def _links(paper: dict) -> str:
    links = []
    if paper.get("arxiv"):
        links.append(f"[arXiv](https://arxiv.org/abs/{paper['arxiv']})")
    if paper.get("doi"):
        links.append(f"[DOI](https://doi.org/{paper['doi']})")
    if paper.get("code"):
        links.append(f"[Code]({paper['code']})")
    badge = paper.get("badge") or ("First author" if paper.get("me_index") == 0 else None)
    if badge:
        links.append(f"[{escape_md(badge)}]{{.pub-badge}}")
    return " ".join(links)


def _paper_block(paper: dict) -> str:
    venue = escape_md(paper["journal"]) if paper.get("journal") else "arXiv preprint"
    lines = [
        "::: {.pub}",
        f"[{paper['year']}]{{.pub-year}}",
        "",
        "::: {.pub-body}",
        f"[{escape_md(paper['title'])}]{{.pub-title}}",
        f"[{format_authors(paper)}]{{.pub-authors}}",
        f"[{venue}]{{.pub-venue}}",
    ]
    if paper.get("note"):
        lines.append(f"[{escape_md(paper['note'])}]{{.pub-note}}")
    links = _links(paper)
    if links:
        lines.append(f"[{links}]{{.pub-links}}")
    lines += [":::", ":::", ""]
    return "\n".join(lines)


def _compact_item(paper: dict) -> str:
    links = []
    if paper.get("arxiv"):
        links.append(f"[arXiv](https://arxiv.org/abs/{paper['arxiv']})")
    if paper.get("doi"):
        links.append(f"[DOI](https://doi.org/{paper['doi']})")
    tail = f" · {' · '.join(links)}" if links else ""
    return f"- {paper['year']} · {escape_md(paper['title'])}{tail}"


def _sorted(papers: list[dict]) -> list[dict]:
    return sorted(papers, key=lambda p: (not p.get("pin"), -int(p["year"]), p["title"].lower()))


def _format_date(iso: str) -> str:
    d = datetime.fromisoformat(iso.replace("Z", "+00:00"))
    return f"{d.day} {d.strftime('%b %Y')}"


def render_page(papers: list[dict], fetched_at: str | None) -> str:
    groups = {key: [] for key, _ in TABS}
    for p in papers:
        groups[classify(p)].append(p)
    out = ["::: {.panel-tabset}", ""]
    for key, label in TABS:
        items = _sorted(groups[key])
        if not items:
            continue
        out += [f"## {label} ({len(items)})", "", "::: {.pub-list}", ""]
        if key == "collaboration":
            pinned = [p for p in items if p.get("pin")]
            rest = [p for p in items if not p.get("pin")]
            out += [_paper_block(p) for p in pinned]
            if rest:
                out += ["::: {.pub-compact}", ""] + [_compact_item(p) for p in rest] + ["", ":::", ""]
        else:
            out += [_paper_block(p) for p in items]
        out += [":::", ""]
    out += [":::", ""]
    if fetched_at:
        out.append(f"[Updated weekly from INSPIRE-HEP. Last update: {_format_date(fetched_at)}.]{{.pub-footer}}")
    else:
        out.append("[Publication list from manual entries only.]{.pub-footer}")
    return "\n".join(out) + "\n"
