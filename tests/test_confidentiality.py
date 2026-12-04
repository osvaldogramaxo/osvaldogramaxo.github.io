"""Block deployment if unpublished results or private details reach the public site or CV.
The real banned phrases are private (GitHub secret / git-ignored file); tests use made-up ones."""
import subprocess
from pathlib import Path

import pytest

from check_confidentiality import find_leaks, load_patterns, public_files, MissingPatterns

REPO = Path(__file__).resolve().parents[1]
FAKE = ["zebrafish", r"\d\d\s?% of baseline", r"(?-i:\bXYZ\b)"]


def test_scanner_catches_banned(tmp_path):
    f = tmp_path / "x.html"
    f.write_text("Zebrafish reach 87 % of baseline at XYZ. Mail ogf1996@gmail.com")
    hits = {pattern for _, pattern in find_leaks([f], FAKE)}
    assert hits == set(FAKE) | {r"ogf1996@gmail\.com"}


def test_case_sensitive_pattern(tmp_path):
    f = tmp_path / "y.html"
    f.write_text("xyz and aXYZb")
    assert find_leaks([f], FAKE) == []


def test_email_allowed_in_cv_only(tmp_path):
    cv = tmp_path / "cv-public.tex"
    cv.write_text(r"\href{mailto:ogf1996@gmail.com}{ogf1996@gmail.com}")
    assert find_leaks([cv], FAKE) == []


def test_patterns_from_env_ignore_comments():
    env = {"CONFIDENTIAL_PATTERNS": "# comment\nzebrafish\n\n  walrus  \n"}
    assert load_patterns(env=env, local=Path("/nonexistent")) == ["zebrafish", "walrus"]


def test_patterns_from_local_file(tmp_path):
    f = tmp_path / "p.txt"
    f.write_text("narwhal\n")
    assert load_patterns(env={}, local=f) == ["narwhal"]


def test_ci_without_patterns_fails_closed():
    with pytest.raises(MissingPatterns):
        load_patterns(env={"CI": "true"}, local=Path("/nonexistent"))


def test_pdf_without_pdftotext_fails_closed(tmp_path, monkeypatch):
    import check_confidentiality
    pdf = tmp_path / "cv-public.pdf"
    pdf.write_bytes(b"%PDF-1.4")
    monkeypatch.setattr(check_confidentiality.shutil, "which", lambda _: None)
    with pytest.raises(RuntimeError):
        find_leaks([pdf], FAKE)


def test_public_files_cover_search_index_and_svgs(tmp_path):
    (tmp_path / "_site" / "assets").mkdir(parents=True)
    for name in ("index.html", "search.json", "assets/a.svg", "sitemap.xml"):
        (tmp_path / "_site" / name).write_text("x")
    names = {p.name for p in public_files(tmp_path)}
    assert {"index.html", "search.json", "a.svg", "sitemap.xml"} <= names


def test_public_site_and_cv_clean():
    files = public_files(REPO)
    if not any(p.suffix == ".html" for p in files):
        pytest.skip("No rendered site in _site/; run `quarto render` first.")
    patterns = load_patterns()
    if not patterns:
        pytest.skip("No private pattern list here (set CONFIDENTIAL_PATTERNS or private/confidential-patterns.txt).")
    assert find_leaks(files, patterns) == []


def test_private_paths_ignored():
    # Paths inside the directories: the directories don't exist on a fresh checkout.
    paths = ["docs/superpowers/x.md", "private/x.tex", "private/confidential-patterns.txt"]
    out = subprocess.run(["git", "check-ignore", *paths], cwd=REPO, capture_output=True, text=True).stdout.split()
    assert out == paths


def test_no_banned_phrase_in_tracked_files():
    patterns = load_patterns()
    if not patterns:
        pytest.skip("No private pattern list here.")
    tracked = subprocess.run(["git", "ls-files"], cwd=REPO, capture_output=True, text=True).stdout.split()
    files = [REPO / t for t in tracked if not t.endswith((".png", ".pdf", "inspire.json"))]
    # Skip binaries (images, GIFs): random bytes can match short patterns. Same NUL test as git.
    files = [f for f in files if b"\0" not in f.read_bytes()[:8000]]
    assert find_leaks(files, patterns, web_only=False) == []
