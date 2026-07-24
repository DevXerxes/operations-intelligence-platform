# Ingestion — the most important module in OIP

All external operational data enters here. Nothing writes to core tables
except through this pipeline.

## Pipeline stages

```
raw upload → parse → validate → normalize → stage → approve → commit
```

1. **parse** — one parser per source format (Cortex CSV export, scorecard PDF/CSV,
   Netradyne export, manual form entry). Parsers only convert format; no judgment.
2. **validate** — schema checks, range checks, duplicate detection, referential
   checks (unknown driver ID? unknown route?). Failures produce actionable errors,
   not silent drops.
3. **normalize** — map source fields to canonical models (Driver, Route, Shift,
   ScorecardWeek). Source-specific naming dies here.
4. **stage** — validated batches land in staging tables with full lineage
   (who uploaded, when, source file hash).
5. **approve** — a human with `intake.approve` reviews flagged anomalies.
6. **commit** — batch is promoted to core tables atomically. Re-uploads of the
   same file hash are rejected.

## Rules

- Every batch is idempotent and traceable to its source file.
- Reject loudly, never coerce silently.
- New source = new parser module + fixture file in tests/fixtures/. No exceptions.
