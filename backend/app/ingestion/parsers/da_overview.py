"""Parser for generic delivery-operations scorecard exports.

Handles both known variants of the export:
- Weekly           (Delivery_Overview_Dashboard_<provider>_<hub>_<week>.csv)
- Trailing 6-week  (Delivery_Overview_Dashboard_Trailing_Six_Week_<provider>_<hub>_<week>.csv)

Format quirks represented in the generated demo fixtures:
- File starts with a UTF-8 BOM.
- Column 'Delivery Associate ' has a trailing space.
- Weekly variant has CED / CED Tier / CED Weight Applied; trailing variant has
  only 'CED Score' (empty in observed data). Parser treats all as optional.
- FICO columns exist but are always empty (weight 0).
- Metric weights can vary per row when an associate is missing
  metrics. Never assume constant weights.
- POD is a percentage string ('99.7%'); everything else numeric or empty.

Parsers convert format only. Validation (range checks, duplicate DAs,
anomaly flags) lives in ingestion/validators.
"""
from __future__ import annotations

import csv
import io
import re
from dataclasses import dataclass, field
from typing import Any

# Canonical metric names -> column prefix in the export
METRICS = {
    "fico": "FICO Metric",
    "speeding": "Speeding Event Rate",
    "seatbelt_off": "Seatbelt-Off Rate",
    "distractions": "Distractions Rate",
    "sign_signal": "Sign/ Signal Violations Rate",
    "following_distance": "Following Distance Rate",
    "cdf_dpmo": "CDF DPMO",
    "ced": "CED",
    "delivery_completion_dpmo": "Delivery Completion DPMO",
    "dsb": "DSB",
    "pod": "POD",
    "psb": "PSB",
}

FILENAME_RE = re.compile(
    r"Delivery_Overview_Dashboard_(?P<trailing>Trailing_Six_Week_)?"
    r"(?P<dsp>[A-Z0-9]+)_(?P<station>[A-Z0-9]+)_(?P<week>\d{4}-W\d{2})",
)


class ParseError(Exception):
    """Raised when the file does not match the known export format."""


@dataclass
class MetricReading:
    value: float | None = None
    tier: str | None = None
    score: float | None = None
    weight: float | None = None


@dataclass
class DAScorecardRow:
    week: str
    da_name: str
    transporter_id: str
    overall_standing: str
    overall_score: float | None
    packages_delivered: int | None
    metrics: dict[str, MetricReading] = field(default_factory=dict)


@dataclass
class DAOverviewBatch:
    variant: str  # "weekly" | "trailing_6w"
    dsp_code: str | None
    station: str | None
    week: str | None  # from filename; rows carry their own week too
    rows: list[DAScorecardRow] = field(default_factory=list)


def _num(raw: str | None) -> float | None:
    if raw is None:
        return None
    raw = raw.strip().rstrip("%")
    if raw == "":
        return None
    try:
        return float(raw)
    except ValueError:
        return None


def _get(row: dict[str, str], key: str) -> str | None:
    """Column access tolerant of missing columns (variant drift)."""
    return row.get(key)


def parse_filename(filename: str) -> dict[str, Any]:
    m = FILENAME_RE.search(filename)
    if not m:
        return {"variant": None, "dsp": None, "station": None, "week": None}
    return {
        "variant": "trailing_6w" if m.group("trailing") else "weekly",
        "dsp": m.group("dsp"),
        "station": m.group("station"),
        "week": m.group("week"),
    }


def parse(content: bytes, filename: str = "") -> DAOverviewBatch:
    """Parse a DA Overview export. Raises ParseError on structural mismatch."""
    text = content.decode("utf-8-sig")  # strips BOM
    reader = csv.DictReader(io.StringIO(text))
    if reader.fieldnames is None:
        raise ParseError("Empty file")

    fields = {f.strip(): f for f in reader.fieldnames}  # stripped -> actual
    required = {"Week", "Delivery Associate", "Transporter ID", "Overall Standing", "Overall Score"}
    missing = required - set(fields)
    if missing:
        raise ParseError(f"Not a DA Overview export — missing columns: {sorted(missing)}")

    meta = parse_filename(filename)
    variant = meta["variant"] or (
        "weekly" if "CED Tier" in fields else "trailing_6w"
    )

    batch = DAOverviewBatch(
        variant=variant, dsp_code=meta["dsp"], station=meta["station"], week=meta["week"]
    )

    for raw in reader:
        row = DAScorecardRow(
            week=(raw[fields["Week"]] or "").strip(),
            da_name=(raw[fields["Delivery Associate"]] or "").strip(),
            transporter_id=(raw[fields["Transporter ID"]] or "").strip(),
            overall_standing=(raw[fields["Overall Standing"]] or "").strip(),
            overall_score=_num(raw[fields["Overall Score"]]),
            packages_delivered=(
                int(v) if (v := _num(_get(raw, fields.get("Packages Delivered", "")))) is not None
                else None
            ),
        )
        for name, prefix in METRICS.items():
            value_col = prefix if prefix in ("CDF DPMO", "CED", "DSB", "POD", "PSB") else f"{prefix} (per trip)"
            if prefix == "FICO Metric":
                value_col = "FICO Metric"
            tier_col = f"{prefix} Tier" if f"{prefix} Tier" in fields else f"{prefix} DPMO Tier"
            score_col = f"{prefix} Score" if f"{prefix} Score" in fields else f"{prefix} DPMO Score"
            weight_col = f"{prefix} Weight Applied" if f"{prefix} Weight Applied" in fields else f"{prefix} DPMO Weight Applied"

            reading = MetricReading(
                value=_num(_get(raw, fields.get(value_col, ""))),
                tier=((_get(raw, fields.get(tier_col, "")) or "").strip() or None),
                score=_num(_get(raw, fields.get(score_col, ""))),
                weight=_num(_get(raw, fields.get(weight_col, ""))),
            )
            if any(v is not None for v in (reading.value, reading.tier, reading.score, reading.weight)):
                row.metrics[name] = reading
        batch.rows.append(row)

    if not batch.rows:
        raise ParseError("Export contained a header but zero data rows")
    return batch
