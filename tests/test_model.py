import copy
from pubs.model import format_name, format_journal, normalize, classify


def by_id(records, cn):
    return copy.deepcopy(next(r for r in records if r["control_number"] == cn))


def test_format_name_initials():
    assert format_name("Font, José A.") == "J. A. Font"
    assert format_name("Gramaxo Freitas, Osvaldo") == "O. Gramaxo Freitas"
    assert format_name("LIGO Scientific") == "LIGO Scientific"


def test_format_journal_spacing():
    info = {"journal_title": "Phys.Rev.D", "journal_volume": "112", "artid": "043026", "year": 2025}
    assert format_journal(info) == "Phys. Rev. D 112, 043026"
    assert format_journal({}) is None


def test_normalize_skips_conference(sample_records):
    assert normalize(by_id(sample_records, 2700001)) is None


def test_normalize_me_index_first_author(sample_records):
    p = normalize(by_id(sample_records, 2857001))
    assert p["me_index"] == 0
    assert p["id"] == "inspire:2857001"
    assert p["authors"][0] == "O. Gramaxo Freitas"
    assert p["year"] == 2025
    assert p["arxiv"] == "2412.06946"
    assert p["doi"] == "10.1103/7bkx-hs53"
    assert classify(p) == "journal"


def test_collaboration_without_me_in_authors(sample_records):
    p = normalize(by_id(sample_records, 2840001))
    assert p["me_index"] is None
    assert p["collaboration"] == "LIGO Scientific, Virgo, KAGRA"
    assert classify(p) == "collaboration"


def test_twenty_authors_is_collaboration(sample_records):
    r = by_id(sample_records, 2857001)
    r["author_count"] = 20
    assert classify(normalize(r)) == "collaboration"
    r["author_count"] = 19
    assert classify(normalize(r)) == "journal"


def test_preprint_without_journal(sample_records):
    p = normalize(by_id(sample_records, 3050001))
    assert p["journal"] is None
    assert p["year"] == 2026
    assert classify(p) == "preprint"


def test_preprint_becomes_journal(sample_records):
    r = by_id(sample_records, 3050001)
    r["publication_info"] = [{"journal_title": "Phys.Rev.D", "journal_volume": "115", "artid": "024001", "year": 2027}]
    assert classify(normalize(r)) == "journal"


def test_erratum_ignored(sample_records):
    p = normalize(by_id(sample_records, 2600001))
    assert p["journal"] == "Phys. Rev. D 110, 064037"
    assert p["year"] == 2024
    assert p["me_index"] == 2


def test_me_by_inspire_profile_link(sample_records):
    r = by_id(sample_records, 2857001)
    r["authors"][0] = {"full_name": "Freitas, Osvaldo G.",
                       "record": {"$ref": "https://inspirehep.net/api/authors/1903474"}}
    p = normalize(r)
    assert p["me_index"] == 0
    assert p["authors"][0] == "O. Gramaxo Freitas"


def test_other_freitas_not_me(sample_records):
    r = by_id(sample_records, 3050001)
    r["authors"] = [{"full_name": "Freitas, Felipe F.", "record": {"$ref": "https://inspirehep.net/api/authors/1317288"}}]
    assert normalize(r)["me_index"] is None
