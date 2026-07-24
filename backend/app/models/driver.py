from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class Driver(Base):
    """A Delivery Associate.

    Identity anchor is the source system's transporter_id; names can drift (spelling,
    re-keying) and are updated in place on re-import. A DA is never deleted;
    status flips to 'inactive' so history stays intact.
    """

    __tablename__ = "drivers"
    __table_args__ = (UniqueConstraint("organization_id", "transporter_id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    organization_id: Mapped[int] = mapped_column(ForeignKey("organizations.id"))
    transporter_id: Mapped[str] = mapped_column(String(30), index=True)
    full_name: Mapped[str] = mapped_column(String(160))
    status: Mapped[str] = mapped_column(String(20), default="active")  # active|inactive
    first_seen_week: Mapped[str | None] = mapped_column(String(8))     # '2026-W28'
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), onupdate=func.now()
    )
