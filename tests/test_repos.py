from pathlib import Path
import build_repos

REPO = Path(__file__).resolve().parents[1]


def test_no_repos_renders_nothing():
    assert build_repos.render_repos([]) == ""


def test_repo_item():
    md = build_repos.render_repos([{"name": "dansur", "url": "https://github.com/o/dansur",
                                    "description": "Neural NR surrogate_HM"}])
    assert "## Selected repositories" in md
    assert "- [dansur](https://github.com/o/dansur): Neural NR surrogate\\_HM" in md


def test_repo_file_parses_and_builds(tmp_path):
    out = tmp_path / "repos.md"
    build_repos.main(REPO / "data" / "repos.yml", out)
    assert out.exists()
