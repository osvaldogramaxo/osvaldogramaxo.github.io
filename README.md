# osvaldogramaxo.github.io

Personal research website of Osvaldo Gramaxo de Freitas, built with [Quarto](https://quarto.org)
and published to GitHub Pages by the `publish` workflow.

Every push to `main` rebuilds and publishes the site. You never need Quarto installed: all routine
edits can be made in the GitHub web editor (open a file, click the pencil icon, commit).

## One-time setup

1. Settings → Pages → Build and deployment → Source: **GitHub Actions**.
2. Settings → Secrets and variables → Actions → New repository secret named
   `CONFIDENTIAL_PATTERNS`, containing the private list of phrases that must never be published
   (one per line). Without it, the site is not deployed.

## Publications

The Publications page is built from INSPIRE-HEP (author profile 1903474, found through the ORCID).

- **Updates:** automatically every Monday. To update now: Actions → publish → Run workflow.
- **If INSPIRE is down** or returns an odd result, the update is skipped and the last list is kept.
- **Sorting:** collaboration papers (named collaboration or 20+ authors), preprints (no journal
  reference yet), journal papers (the rest). Conference proceedings and theses are not listed.
- **Adding or fixing something:** edit `data/publications-manual.yml`. The comments at the top
  explain each option: add a paper INSPIRE doesn't have, change a badge, pin a paper, correct a
  journal reference, add a code link, or hide a record.

## Other routine edits

| What | Where |
|------|-------|
| Bio, links, "Recent" news | `index.qmd` |
| Research descriptions | `research.qmd` (card graphics in `assets/research/`) |
| CV page summary | `cv.qmd` |
| CV PDF | `cv/cv-public.tex` (compiled automatically on every build) |
| Repositories on the Code page | `data/repos.yml` |
| Colours and fonts | `theme/` |

## Safety check

Before every deployment, `tests/test_confidentiality.py` scans the built site and the public CV
for the phrases in the `CONFIDENTIAL_PATTERNS` secret. If anything matches, the site is not
published. The list is deliberately not stored in this public repository. When a result is
published and you want to mention it, remove its line from the secret first.

## Building locally (optional)

```bash
pip install -r requirements.txt quarto-cli
python -m pytest -q
quarto preview
```
