import json
import pytest
import requests
from pubs.fetch import fetch_records, update_cache, FetchError
import fetch_publications

NOW = "2026-12-07T05:17:00+00:00"


class FakeResp:
    def __init__(self, payload=None, status=200):
        self.payload, self.status_code = payload, status

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.HTTPError(f"{self.status_code}")

    def json(self):
        if isinstance(self.payload, Exception):
            raise self.payload
        return self.payload


class FakeSession:
    """Answers each query string from a dict of {q: [hits...]}, paginating by size/page."""
    def __init__(self, by_query=None, status=200, raises=None, author_recid=1903474):
        self.by_query, self.status, self.raises, self.calls = by_query or {}, status, raises, []
        self.author_recid = author_recid

    def get(self, url, params=None, timeout=None):
        self.calls.append(dict(params, url=url))
        if self.raises:
            raise self.raises
        if self.status != 200:
            return FakeResp(status=self.status)
        if url.endswith("/authors"):
            hits = [{"metadata": {"control_number": self.author_recid}}] if self.author_recid else []
            return FakeResp({"hits": {"total": len(hits), "hits": hits}})
        hits = self.by_query.get(params["q"], [])
        size, page = int(params["size"]), int(params["page"])
        chunk = hits[(page - 1) * size: page * size]
        return FakeResp({"hits": {"total": len(hits), "hits": [{"metadata": h} for h in chunk]}})


def recs(n, start=0):
    return [{"control_number": start + i, "titles": [{"title": f"T{i}"}]} for i in range(n)]


def test_pagination_by_author_record():
    s = FakeSession({"authors.recid:1903474": recs(150)})
    out = fetch_records("0000-0002-2898-1256", s)
    assert len(out) == 150
    assert s.calls[0]["q"] == "ids.value:0000-0002-2898-1256"
    lit = [c for c in s.calls if c["url"].endswith("/literature")]
    assert [c["page"] for c in lit] == [1, 2]


def test_fallback_to_orcid_query_without_author_record():
    s = FakeSession({"orcid:0000-0002-2898-1256": recs(3)}, author_recid=None)
    out = fetch_records("0000-0002-2898-1256", s)
    assert len(out) == 3
    assert s.calls[-1]["q"] == "orcid:0000-0002-2898-1256"


def test_http_error_raises():
    with pytest.raises(FetchError):
        fetch_records("0000-0002-2898-1256", FakeSession(status=503))


def test_timeout_raises():
    with pytest.raises(FetchError):
        fetch_records("0000-0002-2898-1256", FakeSession(raises=requests.Timeout("slow")))


def test_malformed_json_raises():
    class Bad(FakeSession):
        def get(self, url, params=None, timeout=None):
            return FakeResp(ValueError("not json"))
    with pytest.raises(FetchError):
        fetch_records("0000-0002-2898-1256", Bad())


def write_cache(path, hits):
    path.write_text(json.dumps({"fetched_at": "2026-11-30T05:17:00+00:00", "hits": hits}))


def test_refuse_empty(tmp_path):
    c = tmp_path / "inspire.json"
    write_cache(c, recs(30))
    before = c.read_bytes()
    assert update_cache([], c, now=NOW) is False
    assert c.read_bytes() == before


def test_refuse_big_drop(tmp_path):
    c = tmp_path / "inspire.json"
    write_cache(c, recs(30))
    before = c.read_bytes()
    assert update_cache(recs(10), c, now=NOW) is False
    assert c.read_bytes() == before


def test_accept_growth(tmp_path):
    c = tmp_path / "inspire.json"
    write_cache(c, recs(30))
    assert update_cache(recs(32), c, now=NOW) is True
    data = json.loads(c.read_text())
    assert data["fetched_at"] == NOW and len(data["hits"]) == 32


def test_first_run_without_cache(tmp_path):
    c = tmp_path / "inspire.json"
    assert update_cache(recs(5), c, now=NOW) is True


def test_stable_output(tmp_path):
    a, b = tmp_path / "a.json", tmp_path / "b.json"
    update_cache(recs(5), a, now=NOW)
    update_cache(list(reversed(recs(5))), b, now=NOW)
    assert a.read_bytes() == b.read_bytes()


def test_cli_never_fails(tmp_path, capsys):
    code = fetch_publications.main(session=FakeSession(raises=requests.ConnectionError("down")),
                                   cache=tmp_path / "inspire.json")
    assert code == 0
    assert "::warning::" in capsys.readouterr().out


def test_fields_include_author_profile_link():
    from pubs.fetch import FIELDS
    assert "authors.record" in FIELDS.split(",")


def test_large_author_lists_trimmed_but_me_kept():
    from pubs.fetch import slim_record
    me = {"full_name": "Freitas, Osvaldo G.", "record": {"$ref": "https://inspirehep.net/api/authors/1903474"}}
    authors = [{"full_name": f"A{i}, B."} for i in range(1600)]
    authors[900] = me
    r = slim_record({"control_number": 1, "author_count": 1600, "authors": authors})
    assert len(r["authors"]) <= 11
    assert me in r["authors"]
    assert r["author_count"] == 1600


def test_short_author_lists_untouched():
    from pubs.fetch import slim_record
    authors = [{"full_name": f"A{i}, B."} for i in range(9)]
    assert slim_record({"author_count": 9, "authors": authors})["authors"] == authors


def test_fetch_records_returns_slim_records():
    big = [{"control_number": 1, "author_count": 500, "authors": [{"full_name": f"A{i}, B."} for i in range(500)]}]
    s = FakeSession({"authors.recid:1903474": big})
    assert len(fetch_records("0000-0002-2898-1256", s)[0]["authors"]) <= 11


def test_malformed_author_lookup_raises_fetch_error():
    class Bad(FakeSession):
        def get(self, url, params=None, timeout=None):
            if url.endswith("/authors"):
                return FakeResp({"hits": {"total": 1, "hits": [{"oops": 1}]}})
            return super().get(url, params, timeout)
    with pytest.raises(FetchError):
        fetch_records("0000-0002-2898-1256", Bad())
