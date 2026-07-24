from sqlalchemy import JSON, Float, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base

WINDOWS = ("week", "trailing_6w")


class DAScorecard(Base):
    """One DA's scorecard for one week in one window (weekly or trailing 6-wk).

    Key metrics get real columns — they're what dashboards filter and sort on.
    The complete parsed detail (every metric's value/tier/score/weight) lives
    in metrics_json so no fidelity is lost when the source format drifts.

    quarantined: row failed validation (e.g. score 0 with no packages) and is
    excluded from all aggregates until a manager clears or rejects it.
    """

    __tablename__ = "da_scorecards"
    __table_args__ = (
        UniqueConstraint("driver_id", "week", "window", name="uq_scorecard_driver_week_window"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    organization_id: Mapped[int] = mapped_column(ForeignKey("organizations.id"))
    driver_id: Mapped[int] = mapped_column(ForeignKey("drivers.id"), index=True)
    batch_id: Mapped[int] = mapped_column(ForeignKey("intake_batches.id"), index=True)

    week: Mapped[str] = mapped_column(String(8), index=True)   # '2026-W28'
    window: Mapped[str] = mapped_column(String(12))            # WINDOWS

    overall_standing: Mapped[str | None] = mapped_column(String(12))
    overall_score: Mapped[float | None] = mapped_column(Float)
    packages_delivered: Mapped[int | None] = mapped_column(Integer)

    cdf_dpmo: Mapped[float | None] = mapped_column(Float)
    dcr_dpmo: Mapped[float | None] = mapped_column(Float)  # Delivery Completion DPMO
    pod_pct: Mapped[float | None] = mapped_column(Float)
    speeding_rate: Mapped[float | None] = mapped_column(Float)
    seatbelt_off_rate: Mapped[float | None] = mapped_column(Float)
    distractions_rate: Mapped[float | None] = mapped_column(Float)
    sign_signal_rate: Mapped[float | None] = mapped_column(Float)
    following_distance_rate: Mapped[float | None] = mapped_column(Float)

    metrics_json: Mapped[dict | None] = mapped_column(JSON)

    quarantined: Mapped[bool] = mapped_column(default=False)
    quarantine_reason: Mapped[str | None] = mapped_column(String(255))
