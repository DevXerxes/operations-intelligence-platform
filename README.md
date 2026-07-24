# Operations Intelligence Platform

A privacy-safe backend prototype for turning synthetic last-mile delivery exports into validated operational records and exception-ready data.

> This public repository uses generated sample data only. It does not contain employer, customer, employee, route, or production information.

## Problem

Delivery teams often receive weekly performance exports as inconsistent CSV files. Manual review is slow, repeated files can create duplicate records, and malformed rows can distort reporting.

## Solution

This project demonstrates an ingestion pipeline that:

- recognizes weekly and trailing six-week export variants;
- normalizes inconsistent headers and optional columns;
- parses percentages and numeric metrics safely;
- preserves full metric detail in JSON while promoting key fields to database columns;
- rejects duplicate source files and duplicate weekly scorecards; and
- quarantines incomplete rows before they reach aggregates.

## Technology

- Python 3.12
- FastAPI
- SQLAlchemy 2
- PostgreSQL-ready models
- SQLite in-memory tests
- Pytest

## Project preview

![Privacy-safe ingestion pipeline](docs/pipeline-preview.png)

## Repository structure

```text
backend/
  app/
    core/          configuration and role permissions
    db/            SQLAlchemy base and session setup
    ingestion/     CSV parsing
    models/        normalized operational records
  tests/
    fixtures/      generated sample CSV exports
```

## Setup

```bash
cd backend
python -m venv .venv
python -m pip install -e ".[dev]"
python -m pytest
uvicorn app.main:app --reload
```

Open `http://127.0.0.1:8000/health` to verify the API.

## Representative test coverage

- weekly and trailing-window filename parsing;
- header drift and optional metric handling;
- duplicate driver and scorecard safeguards;
- duplicate file-hash rejection;
- quarantine-safe aggregation; and
- preservation of full metric detail.

## Challenges solved

The main design challenge was separating file-format tolerance from data-quality enforcement. The parser converts inconsistent exports into a predictable shape; database constraints and quarantine flags then protect downstream reporting.

## Lessons learned

- Treat external files as untrusted input.
- Keep a synthetic fixture beside every parser.
- Preserve raw metric fidelity while exposing commonly queried fields.
- Build privacy into the public-demo workflow instead of cleaning data after publication.

## Status

The parser, models, health endpoint, and automated tests form a working backend foundation. Authentication, upload UI, and production deployment are intentionally outside this portfolio version.
