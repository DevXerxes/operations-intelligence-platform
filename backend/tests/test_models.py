"""End-to-end tests using generated operational data and an in-memory database."""
import hashlib
from pathlib import Path

import pytest
from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import Session

from app.db.base import Base
from app.ingestion.parsers.da_overview import parse
from app.models import DAScorecard, Driver, IntakeBatch, Organization, User

FIXTURES = Path(__file__).parent / "fixtures"
WEEKLY = "Delivery_Overview_Dashboard_DEMO_HUB1_2026-W28.csv"


@pytest.fixture()
def db():
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        yield session


def seed(db: Session) -> tuple[Organization, User]:
    org = Organization(name="Demo Delivery Co.", dsp_code="DEMO", station_code="HUB1")
    db.add(org)
    db.flush()
    manager = User(
        organization_id=org.id,
        email="manager@example.test",
        password_hash="x",
        display_name="Demo Manager",
        title="Operations Manager",
        role="manager",
    )
    db.add(manager)
    db.flush()
    return org, manager


def load_weekly(db: Session):
    org, manager = seed(db)
    content = (FIXTURES / WEEKLY).read_bytes()
    batch = IntakeBatch(
        organization_id=org.id,
        source_type="da_overview_weekly",
        filename=WEEKLY,
        file_hash=hashlib.sha256(content).hexdigest(),
        uploaded_by_id=manager.id,
    )
    db.add(batch)
    db.flush()

    parsed = parse(content, WEEKLY)
    for row in parsed.rows:
        driver = Driver(
            organization_id=org.id,
            transporter_id=row.transporter_id,
            full_name=row.da_name,
            first_seen_week=row.week,
        )
        db.add(driver)
        db.flush()
        quarantine = row.overall_score in (None, 0.0) and not row.packages_delivered
        db.add(
            DAScorecard(
                organization_id=org.id,
                driver_id=driver.id,
                batch_id=batch.id,
                week=row.week,
                window="week",
                overall_standing=row.overall_standing,
                overall_score=row.overall_score,
                packages_delivered=row.packages_delivered,
                cdf_dpmo=(row.metrics.get("cdf_dpmo").value if "cdf_dpmo" in row.metrics else None),
                pod_pct=(row.metrics.get("pod").value if "pod" in row.metrics else None),
                metrics_json={k: vars(v) for k, v in row.metrics.items()},
                quarantined=quarantine,
                quarantine_reason="zero score, zero packages" if quarantine else None,
            )
        )
    batch.row_count = len(parsed.rows)
    db.commit()
    return org, manager, batch


def test_full_load_from_synthetic_fixture(db):
    _, _, batch = load_weekly(db)
    assert db.scalar(select(func.count()).select_from(Driver)) == 4
    assert db.scalar(select(func.count()).select_from(DAScorecard)) == 4
    assert batch.row_count == 4


def test_duplicate_scorecard_rejected(db):
    load_weekly(db)
    existing = db.scalars(select(DAScorecard)).first()
    db.add(
        DAScorecard(
            organization_id=existing.organization_id,
            driver_id=existing.driver_id,
            batch_id=existing.batch_id,
            week=existing.week,
            window=existing.window,
        )
    )
    from sqlalchemy.exc import IntegrityError

    with pytest.raises(IntegrityError):
        db.commit()


def test_duplicate_file_hash_rejected(db):
    org, manager, batch = load_weekly(db)
    db.add(
        IntakeBatch(
            organization_id=org.id,
            source_type="da_overview_weekly",
            filename="copy.csv",
            file_hash=batch.file_hash,
            uploaded_by_id=manager.id,
        )
    )
    from sqlalchemy.exc import IntegrityError

    with pytest.raises(IntegrityError):
        db.commit()


def test_aggregates_exclude_quarantined(db):
    load_weekly(db)
    clean_avg = db.scalar(
        select(func.avg(DAScorecard.overall_score)).where(DAScorecard.quarantined.is_(False))
    )
    raw_avg = db.scalar(select(func.avg(DAScorecard.overall_score)))
    assert clean_avg is not None and raw_avg is not None
    assert clean_avg >= raw_avg


def test_metrics_json_preserves_full_fidelity(db):
    load_weekly(db)
    demo_driver = db.scalar(select(Driver).where(Driver.transporter_id == "DEMO-001"))
    scorecard = db.scalar(select(DAScorecard).where(DAScorecard.driver_id == demo_driver.id))
    assert scorecard.metrics_json["pod"]["value"] == 100.0
    assert scorecard.metrics_json["cdf_dpmo"]["weight"] == 6.2
