"""Parser tests against generated export fixtures (hub HUB1, 2026-W28).

Rule: no parser without a fixture. The synthetic fixtures model the expected
format so future format drift is visible in test failures.
"""
from pathlib import Path

import pytest

from app.ingestion.parsers.da_overview import ParseError, parse, parse_filename

FIXTURES = Path(__file__).parent / "fixtures"
WEEKLY = "Delivery_Overview_Dashboard_DEMO_HUB1_2026-W28.csv"
TRAILING = "Delivery_Overview_Dashboard_Trailing_Six_Week_DEMO_HUB1_2026-W28.csv"


def load(name: str) -> bytes:
    return (FIXTURES / name).read_bytes()


def test_filename_parsing():
    meta = parse_filename(WEEKLY)
    assert meta == {"variant": "weekly", "dsp": "DEMO", "station": "HUB1", "week": "2026-W28"}
    assert parse_filename(TRAILING)["variant"] == "trailing_6w"


def test_weekly_parses_all_rows():
    batch = parse(load(WEEKLY), WEEKLY)
    assert batch.variant == "weekly"
    assert len(batch.rows) == 4
    assert len({r.transporter_id for r in batch.rows}) == 4


def test_trailing_parses_despite_column_drift():
    batch = parse(load(TRAILING), TRAILING)
    assert batch.variant == "trailing_6w"
    assert len(batch.rows) == 4


def test_known_row_values():
    batch = parse(load(WEEKLY), WEEKLY)
    demo_driver = next(r for r in batch.rows if r.transporter_id == "DEMO-001")
    assert demo_driver.overall_standing == "Platinum"
    assert demo_driver.overall_score == 98.36
    assert demo_driver.packages_delivered == 2418
    assert demo_driver.metrics["pod"].value == 100.0
    assert demo_driver.metrics["cdf_dpmo"].value == 830


def test_weights_are_per_row_not_constant():
    batch = parse(load(TRAILING), TRAILING)
    weights = {
        tuple(sorted((m, r.metrics[m].weight) for m in r.metrics if r.metrics[m].weight))
        for r in batch.rows
    }
    assert len(weights) > 1


def test_rejects_garbage():
    with pytest.raises(ParseError):
        parse(b"col1,col2\n1,2\n", "random.csv")
