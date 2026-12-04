from pathlib import Path
from pubs.manual import load_manual, merge

REPO = Path(__file__).resolve().parents[1]


def inspire_paper(**kw):
    p = {"id": "inspire:1", "title": "T", "authors": ["O. Gramaxo Freitas"], "me_index": 0,
         "author_count": 1, "collaboration": None, "journal": "Phys. Rev. D 1, 1", "year": 2025,
         "arxiv": "2412.06946", "doi": "10.1103/x", "badge": None, "pin": False, "note": None,
         "code": None, "hidden": False}
    p.update(kw)
    return p


EXTRA = {"title": "Grapes", "authors": ["R. Silva", "O. Gramaxo Freitas", "P. Melo-Pinto"],
         "journal": "Expert Syst. Appl. 250, 123891", "year": 2024, "doi": "10.1016/J.ESWA.2024.123891"}


def test_extra_added():
    out = merge([inspire_paper()], {"extra": [EXTRA], "overrides": []})
    assert len(out) == 2
    extra = next(p for p in out if p["title"] == "Grapes")
    assert extra["me_index"] == 1
    assert extra["id"].startswith("manual:")
    assert extra["pin"] is False and extra["hidden"] is False


def test_extra_deduplicated_by_doi():
    out = merge([inspire_paper(doi="10.1016/j.eswa.2024.123891")], {"extra": [EXTRA], "overrides": []})
    assert len(out) == 1


def test_override_badge_and_pin():
    a, b = inspire_paper(id="inspire:1"), inspire_paper(id="inspire:2", arxiv="2410.16565", doi=None)
    out = merge([a, b], {"extra": [], "overrides": [
        {"match": {"arxiv": "2410.16565"}, "pin": True, "badge": "X", "note": "N"}]})
    got = {p["id"]: p for p in out}
    assert got["inspire:2"]["pin"] is True and got["inspire:2"]["badge"] == "X" and got["inspire:2"]["note"] == "N"
    assert got["inspire:1"]["pin"] is False and got["inspire:1"]["badge"] is None


def test_hidden_removed():
    out = merge([inspire_paper()], {"extra": [], "overrides": [{"match": {"id": "inspire:1"}, "hidden": True}]})
    assert out == []


def test_missing_manual_file():
    assert load_manual(Path("nope.yml")) == {"extra": [], "overrides": []}


def test_repo_manual_file_parses():
    m = load_manual(REPO / "data" / "publications-manual.yml")
    assert len(m["extra"]) == 2
    assert len(m["overrides"]) == 2


def test_override_journal_correction():
    out = merge([inspire_paper(doi="10.1088/1361-6382/ac0455", journal="Class. Quant. Grav. 68, 155010")],
                {"extra": [], "overrides": [{"match": {"doi": "10.1088/1361-6382/ac0455"},
                                             "journal": "Class. Quant. Grav. 38, 155010"}]})
    assert out[0]["journal"] == "Class. Quant. Grav. 38, 155010"


import pytest


@pytest.mark.parametrize("arxiv", ["arXiv:2609.03025", "2609.03025v2", " 2609.03025 ", "https://arxiv.org/abs/2609.03025v1"])
def test_extra_dedup_arxiv_forms(arxiv):
    papers = [inspire_paper(arxiv="2609.03025", doi=None)]
    out = merge(papers, {"extra": [dict(EXTRA, doi=None, arxiv=arxiv)], "overrides": []})
    assert len(out) == 1


@pytest.mark.parametrize("doi", ["https://doi.org/10.1103/X", "http://dx.doi.org/10.1103/x", "doi:10.1103/x"])
def test_override_matches_doi_forms(doi):
    out = merge([inspire_paper(doi="10.1103/x")], {"extra": [], "overrides": [{"match": {"doi": doi}, "badge": "B"}]})
    assert out[0]["badge"] == "B"


@pytest.mark.parametrize("match", [{"id": 1}, {"id": "1"}, {"inspire": 1}, {"id": "inspire:1"}])
def test_override_matches_inspire_record_number(match):
    out = merge([inspire_paper(id="inspire:1")], {"extra": [], "overrides": [{"match": match, "hidden": True}]})
    assert out == []


def test_unmatched_overrides_reported():
    from pubs.manual import unmatched_overrides
    manual = {"extra": [], "overrides": [{"match": {"doi": "10.1103/x"}, "badge": "B"},
                                         {"match": {"arxiv": "9999.99999"}, "pin": True}]}
    assert unmatched_overrides([inspire_paper(doi="10.1103/x")], manual) == [{"arxiv": "9999.99999"}]


def test_authors_given_as_string_are_split():
    out = merge([], {"extra": [dict(EXTRA, authors="R. Silva, O. Gramaxo Freitas, P. Melo-Pinto")], "overrides": []})
    assert out[0]["authors"] == ["R. Silva", "O. Gramaxo Freitas", "P. Melo-Pinto"]
