"""OIP API entrypoint.

Routers are registered here and nowhere else.
Business logic belongs in app/services/, not in routers.
"""
from fastapi import FastAPI

from app.core.config import settings

app = FastAPI(
    title="OIP — Operations Intelligence Platform",
    version="0.1.0",
)


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "environment": settings.environment}


# Router registration (uncomment as modules land):
# from app.api import auth, intake, users
# app.include_router(auth.router, prefix="/api/auth", tags=["auth"])
# app.include_router(users.router, prefix="/api/users", tags=["users"])
# app.include_router(intake.router, prefix="/api/intake", tags=["intake"])
