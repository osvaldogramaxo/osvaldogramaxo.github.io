"""Quarto pre-render step: build _generated/repos.md from data/repos.yml."""
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
from pubs.render import escape_md  # noqa: E402

REPO = Path(__file__).resolve().parents[1]


def render_repos(repos: list[dict]) -> str:
    if not repos:
        return ""
    lines = ["## Selected repositories", ""]
    for r in repos:
        desc = f": {escape_md(r['description'])}" if r.get("description") else ""
        lines.append(f"- [{escape_md(r['name'])}]({r['url']}){desc}")
    return "\n".join(lines) + "\n"


def main(src: Path, out: Path) -> None:
    repos = yaml.safe_load(Path(src).read_text(encoding="utf-8")) if Path(src).exists() else []
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    Path(out).write_text(render_repos(repos or []), encoding="utf-8")


if __name__ == "__main__":
    main(REPO / "data" / "repos.yml", REPO / "_generated" / "repos.md")
