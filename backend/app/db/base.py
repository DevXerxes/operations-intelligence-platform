"""Declarative base. All models inherit from Base; importing app.models
registers every table on Base.metadata (Alembic autogenerate depends on this).
"""
from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    pass
