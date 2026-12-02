"""End to end: the demo page has 4 planted implementation bugs; figdiff must flag the page and find them."""
import json
from pathlib import Path

from figdiff.cli import run

DEMO = Path(__file__).resolve().parents[1] / "demo" / "figdiff.yaml"


def test_demo_page_fails_and_regions_are_found(tmp_path):
    assert run(DEMO, tmp_path) == 1
    result = json.loads((tmp_path / "results.json").read_text())[0]["result"]
    assert len(result["regions"]) >= 4  # CTA color, heading size, card spacing, missing badge
    assert (tmp_path / "report.html").stat().st_size > 10_000
