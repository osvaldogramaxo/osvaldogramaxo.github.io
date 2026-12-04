import json
from pathlib import Path
from pubs.render import escape_md, format_authors, render_page
import build_publications

REPO = Path(__file__).resolve().parents[1]
ME = "[O.\u00a0Gramaxo\u00a0Freitas]{.pub-me}"


def paper(**kw):
    p = {"id": "x", "title": "A title", "authors": ["O. Gramaxo Freitas", "J. A. Font"], "me_index": 0,
         "author_count": 2, "collaboration": None, "journal": "Phys. Rev. D 1, 1", "year": 2025,
         "arxiv": "2412.06946", "doi": "10.1103/x", "badge": None, "pin": False, "note": None,
         "code": None, "hidden": False}
    p.update(kw)
    return p


def test_escape_underscore():
    assert escape_md("DANSur_HM") == "DANSur\\_HM"


def test_escape_keeps_math():
    assert escape_md("a few $10^{-5}$ mismatches") == "a few $10^{-5}$ mismatches"


def test_escape_html():
    assert escape_md("<b>&") == "&lt;b&gt;&amp;"


def test_escape_pandoc_specials():
    assert escape_md("x^2 @cite ~y *z*") == "x\\^2 \\@cite \\~y \\*z\\*"


def test_authors_truncated_keeps_me():
    names = [f"A. Author{i}" for i in range(12)]
    names[6] = "O. Gramaxo Freitas"
    out = format_authors(paper(authors=names, me_index=6, author_count=12))
    assert out.startswith("A.\u00a0Author0, A.\u00a0Author1, A.\u00a0Author2")
    assert f"…, {ME}" in out
    assert out.endswith("et al.")


def test_authors_short_list_all_shown():
    out = format_authors(paper())
    assert out == f"{ME}, J.\u00a0A.\u00a0Font"


def test_collab_authors():
    out = format_authors(paper(collaboration="LIGO Scientific, Virgo, KAGRA", authors=["A. B"], me_index=None, author_count=1600))
    assert "LIGO Scientific, Virgo, KAGRA Collaborations" in out
    assert "A. B" not in out
    single = format_authors(paper(collaboration="Virgo", authors=[], me_index=None, author_count=500))
    assert single == "Virgo Collaboration"


def test_tab_order_and_counts():
    papers = [paper(id="j1"), paper(id="j2"), paper(id="p1", journal=None),
              *[paper(id=f"c{i}", collaboration="Virgo", author_count=500) for i in range(3)]]
    md = render_page(papers, "2026-12-01T05:17:00+00:00")
    j, p, c = md.index("## Journal papers (2)"), md.index("## Preprints (1)"), md.index("## Collaboration papers (3)")
    assert j < p < c
    assert "Last update: 1 Dec 2026" in md


def test_empty_tab_omitted():
    md = render_page([paper()], None)
    assert "Preprints" not in md and "Collaboration papers" not in md


def test_first_author_badge():
    md = render_page([paper()], None)
    assert "[First author]{.pub-badge}" in md
    md2 = render_page([paper(me_index=1)], None)
    assert "First author" not in md2


def test_override_badge_wins():
    md = render_page([paper(badge="Lead author (alphabetical)")], None)
    assert "[Lead author (alphabetical)]{.pub-badge}" in md
    assert "First author" not in md


def test_links():
    md = render_page([paper(code="https://github.com/o/r")], None)
    assert "[arXiv](https://arxiv.org/abs/2412.06946)" in md
    assert "[DOI](https://doi.org/10.1103/x)" in md
    assert "[Code](https://github.com/o/r)" in md


def test_preprint_venue():
    md = render_page([paper(journal=None)], None)
    assert "arXiv preprint" in md


def test_newest_first():
    md = render_page([paper(id="a", title="Older", year=2021), paper(id="b", title="Newer", year=2026)], None)
    assert md.index("Newer") < md.index("Older")


def test_collab_pinned_first_with_note():
    papers = [paper(id="c1", title="Plain one", collaboration="Virgo", author_count=500, year=2026),
              paper(id="c2", title="Pinned one", collaboration="Virgo", author_count=500, year=2024, pin=True, note="My contribution")]
    md = render_page(papers, None)
    assert md.index("Pinned one") < md.index("Plain one")
    assert "My contribution" in md


def test_build_without_cache(tmp_path):
    out = tmp_path / "p.md"
    build_publications.main(cache=tmp_path / "none.json", manual=REPO / "data" / "publications-manual.yml", out=out)
    text = out.read_text()
    assert "manual entries only" in text
    assert "Boosting the performance" in text


def test_build_with_cache(tmp_path):
    hits = [h["metadata"] for h in json.loads((REPO / "tests/fixtures/inspire_sample.json").read_text())["hits"]["hits"]]
    cache = tmp_path / "inspire.json"
    cache.write_text(json.dumps({"fetched_at": "2026-12-01T05:17:00+00:00", "hits": hits}))
    out = tmp_path / "p.md"
    build_publications.main(cache=cache, manual=REPO / "data" / "publications-manual.yml", out=out)
    text = out.read_text()
    assert "DANSur\\_HM" in text
    assert "A proceedings contribution" not in text
    assert "Contribution: data analysis within the coherent WaveBurst group" in text


def test_names_do_not_break():
    out = format_authors(paper(authors=["J. A. Font", "P. Melo-Pinto"], me_index=None))
    assert out == "J. A. Font, P. Melo‑Pinto"


def _cache(tmp_path, hits):
    cache = tmp_path / "inspire.json"
    cache.write_text(json.dumps({"fetched_at": "2026-12-01T05:17:00+00:00", "hits": hits}))
    return cache


def test_build_skips_malformed_record(tmp_path, capsys):
    hits = [h["metadata"] for h in json.loads((REPO / "tests/fixtures/inspire_sample.json").read_text())["hits"]["hits"]]
    hits.append({"control_number": 99, "document_type": ["article"]})  # no titles
    out = tmp_path / "p.md"
    build_publications.main(cache=_cache(tmp_path, hits), manual=REPO / "data" / "publications-manual.yml", out=out)
    assert "Deep learning powered" in out.read_text()
    assert "::warning::" in capsys.readouterr().out


def test_build_warns_unmatched_override(tmp_path, capsys):
    manual = tmp_path / "m.yml"
    manual.write_text("overrides:\n  - match: {arxiv: '9999.99999'}\n    pin: true\n")
    build_publications.main(cache=_cache(tmp_path, []), manual=manual, out=tmp_path / "p.md")
    assert "9999.99999" in capsys.readouterr().out
