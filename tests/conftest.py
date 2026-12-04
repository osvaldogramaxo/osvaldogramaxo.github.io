import json
from pathlib import Path
import pytest

FIXTURES = Path(__file__).parent / "fixtures"


@pytest.fixture
def sample_records():
    data = json.loads((FIXTURES / "inspire_sample.json").read_text())
    return [h["metadata"] for h in data["hits"]["hits"]]
