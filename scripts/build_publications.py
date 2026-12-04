"""Quarto pre-render step: build _generated/publications.md from the INSPIRE cache
and data/publications-manual.yml. Never fails the build when the cache is missing."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from pubs.manual import load_manual, merge, unmatched_overrides  # noqa: E402
from pubs.model import normalize  # noqa: E402
from pubs.render import render_page  # noqa: E402

REPO = Path(__file__).resolve().parents[1]


def main(cache: Path, manual: Path, out: Path) -> None:
    fetched_at, hits = None, []
    if Path(cache).exists():
        data = json.loads(Path(cache).read_text(encoding="utf-8"))
        fetched_at, hits = data.get("fetched_at"), data.get("hits", [])
    papers = []
    for h in hits:
        try:
            p = normalize(h)
        except (KeyError, IndexError, TypeError, ValueError) as exc:
            print(f"::warning::Skipping malformed INSPIRE record {h.get('control_number')}: {exc!r}")
            continue
        if p:
            papers.append(p)
    manual_data = load_manual(manual)
    for match in unmatched_overrides(papers + merge([], {"extra": manual_data["extra"], "overrides": []}),
                                     manual_data):
        print(f"::warning::Override in publications-manual.yml matches no paper: {match}")
    papers = merge(papers, manual_data)
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    Path(out).write_text(render_page(papers, fetched_at), encoding="utf-8")


if __name__ == "__main__":
    main(REPO / "data" / "inspire.json", REPO / "data" / "publications-manual.yml",
         REPO / "_generated" / "publications.md")
