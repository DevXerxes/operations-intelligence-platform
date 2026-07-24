from datetime import datetime

from sqlalchemy import DateTime, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class Organization(Base):
    """A delivery organization. Single row in v1, but modeled explicitly."""

    __tablename__ = "organizations"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(120))
    dsp_code: Mapped[str] = mapped_column(String(20))        # e.g. DEMO
    station_code: Mapped[str] = mapped_column(String(20))    # e.g. HUB1
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
