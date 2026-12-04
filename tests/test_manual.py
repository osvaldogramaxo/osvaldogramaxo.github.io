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
