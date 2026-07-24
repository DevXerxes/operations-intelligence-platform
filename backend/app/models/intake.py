from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base

# Batch lifecycle: staged -> approved -> committed, or staged -> rejected.
BATCH_STATUSES = ("staged", "approved", "committed", "rejected")


class IntakeBatch(Base):
    """One uploaded file = one batch. The audit trail and the undo button.

    file_hash (sha256) is unique per org: re-uploading the same file is a
    no-op with a friendly message, not a duplicate dataset.
    Every fact row (e.g. DAScorecard) carries batch_id; rolling back a bad
    upload is DELETE by batch, never row archaeology.
    """

    __tablename__ = "intake_batches"

    id: Mapped[int] = mapped_column(primary_key=True)
    organization_id: Mapped[int] = mapped_column(ForeignKey("organizations.id"))
    source_type: Mapped[str] = mapped_column(String(40))   # 'da_overview_weekly' | 'da_overview_trailing_6w' | ...
    filename: Mapped[str] = mapped_column(String(255))
    file_hash: Mapped[str] = mapped_column(String(64), unique=True)
    status: Mapped[str] = mapped_column(String(20), default="staged")
    row_count: Mapped[int] = mapped_column(Integer, default=0)
    quarantined_count: Mapped[int] = mapped_column(Integer, default=0)
    notes: Mapped[str | None] = mapped_column(Text)         # validator findings, human notes
    uploaded_by_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    uploaded_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    approved_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"))
    approved_at: Mapped[datetime | None] = mapped_column(DateTime)
