"""Find confidential phrases in the public site and CV before they are published.

The phrases themselves are private: they come from the CONFIDENTIAL_PATTERNS environment
variable (a GitHub Actions secret: one regular expression per line, # for comments) or, on
your own machine, from the git-ignored file private/confidential-patterns.txt. Matching is
case-insensitive unless a pattern says otherwise, e.g. (?-i:\\bABC\\b).
Used by tests/test_confidentiality.py, which CI runs before deploying."""
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
LOCAL_PATTERNS = REPO / "private" / "confidential-patterns.txt"
# The web pages keep the address obfuscated; the CV itself may show it.
WEB_ONLY = [r"ogf1996@gmail\.com"]
TEXT_SUFFIXES = {".html", ".json", ".xml", ".svg", ".txt", ".md", ".tex", ".pdf"}


class MissingPatterns(RuntimeError):
    pass


def _parse(text: str) -> list[str]:
    lines = (line.strip() for line in text.splitlines())
    return [line for line in lines if line and not line.startswith("#")]


def load_patterns(env=None, local: Path = LOCAL_PATTERNS) -> list[str]:
    env = os.environ if env is None else env
    if env.get("CONFIDENTIAL_PATTERNS", "").strip():
        return _parse(env["CONFIDENTIAL_PATTERNS"])
    if Path(local).exists():
        return _parse(Path(local).read_text(encoding="utf-8"))
    if env.get("CI"):
        raise MissingPatterns("CONFIDENTIAL_PATTERNS secret is not set; refusing to publish unchecked.")
    return []


def _text(path: Path) -> str:
    if path.suffix == ".pdf":
        if not shutil.which("pdftotext"):
            raise RuntimeError(f"pdftotext is needed to check {path}")
        return subprocess.run(["pdftotext", str(path), "-"], capture_output=True, text=True).stdout
    return path.read_text(encoding="utf-8", errors="ignore")


def find_leaks(files, patterns: list[str], web_only: bool = True) -> list[tuple[str, str]]:
    leaks = []
    for f in files:
        text = _text(Path(f))
        checks = list(patterns)
        if web_only and not Path(f).name.startswith("cv-public"):
            checks += WEB_ONLY
        for pat in checks:
            if re.search(pat, text, flags=re.IGNORECASE):
                leaks.append((str(f), pat))
    return leaks


def public_files(repo: Path) -> list[Path]:
    site = repo / "_site"
    files = sorted(p for p in site.rglob("*") if p.is_file() and p.suffix in TEXT_SUFFIXES
                   and "site_libs" not in p.parts) if site.exists() else []
    files += [p for p in (repo / "cv" / "cv-public.tex", repo / "cv" / "cv-public.pdf") if p.exists()]
    files += sorted((repo / "_generated").glob("*.md"))
    return files


if __name__ == "__main__":
    found = find_leaks(public_files(REPO), load_patterns())
    for f, pat in found:
        print(f"LEAK: pattern {pat!r} in {f}")
    sys.exit(1 if found else 0)
