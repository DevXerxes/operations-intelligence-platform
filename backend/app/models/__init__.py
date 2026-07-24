"""Import all models so Base.metadata knows every table."""
from app.models.driver import Driver
from app.models.intake import IntakeBatch
from app.models.organization import Organization
from app.models.scorecard import DAScorecard
from app.models.user import User

__all__ = ["DAScorecard", "Driver", "IntakeBatch", "Organization", "User"]
