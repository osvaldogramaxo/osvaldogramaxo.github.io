"""Refresh data/inspire.json from INSPIRE-HEP. Always exits 0 so the site still builds
with the last good list; problems are reported as GitHub Actions warnings."""
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import requests  # noqa: E402

from pubs.fetch import FetchError, fetch_records, update_cache  # noqa: E402
from pubs.model import ME_ORCID  # noqa: E402

REPO = Path(__file__).resolve().parents[1]


def main(session=None, cache: Path = REPO / "data" / "inspire.json") -> int:
    session = session or requests.Session()
    now = datetime.now(timezone.utc).replace(microsecond=0).isoformat()
    try:
        records = fetch_records(ME_ORCID, session)
    except FetchError as exc:
        print(f"::warning::Publication update skipped, keeping the last list. {exc}")
        return 0
    if update_cache(records, cache, now=now):
        print(f"Publication cache updated: {len(records)} INSPIRE records.")
    else:
        print(f"::warning::Publication update refused ({len(records)} records looks wrong); keeping the last list.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
