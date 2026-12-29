#!/usr/bin/env python3
"""Loads processed ClimateLens CSVs into DuckDB, creates views, runs SQL QA checks."""
from __future__ import annotations

import json
from pathlib import Path
import duckdb

ROOT = Path(__file__).resolve().parents[2]
PROC = ROOT / "data" / "processed"
SQL_DIR = ROOT / "sql"
META = ROOT / "data" / "metadata"
DB_PATH = PROC / "climatelens.duckdb"


def main() -> int:
    if DB_PATH.exists():
        DB_PATH.unlink()
    con = duckdb.connect(str(DB_PATH))
    tables = {}
    for p in sorted(PROC.glob("*.csv")):
        tname = p.stem
        con.execute(f"CREATE TABLE {tname} AS SELECT * FROM read_csv_auto('{p.as_posix()}', sample_size=-1);")
        cnt = con.execute(f"SELECT COUNT(*) FROM {tname}").fetchone()[0]
        tables[tname] = cnt
        print(f"Loaded {tname}: {cnt:,} rows")

    con.execute((SQL_DIR / "01_analytical_views.sql").read_text(encoding="utf-8"))
    checks = con.execute((SQL_DIR / "02_validation_checks.sql").read_text(encoding="utf-8")).fetchdf()
    print("\n=== SQL Validation Checks ===")
    print(checks.to_string(index=False))

    snap = con.execute("SELECT * FROM vw_global_climate_snapshot WHERE Year IN (1960,1980,2000,2020,2023,2024,2025) ORDER BY Year").fetchdf()
    print("\n=== Global Climate Snapshot (SQL Independent Reference) ===")
    print(snap.to_string(index=False))

    top_risk = con.execute("SELECT ISO3, CountryName, Year, CompositeRiskScore, RiskCategory FROM vw_country_latest_risk_profile ORDER BY CompositeRiskScore DESC LIMIT 10").fetchdf()
    print("\n=== Top 10 Highest Composite Risk Countries (Latest High-Coverage Year) ===")
    print(top_risk.to_string(index=False))

    (META / "sql_validation_summary.json").write_text(json.dumps({
        "tables": tables,
        "total_rows": sum(tables.values()),
        "checks": checks.to_dict(orient="records"),
        "all_passed": bool((checks["issue_count"] == 0).all()),
        "snapshot": snap.where(snap.notna(), None).to_dict(orient="records"),
        "top10_risk": top_risk.to_dict(orient="records"),
    }, indent=2, default=str), encoding="utf-8")
    con.close()
    print(f"\nSaved DuckDB database: {DB_PATH} ({DB_PATH.stat().st_size / 1e6:.2f} MB)")
    return 0 if (checks["issue_count"] == 0).all() else 1


if __name__ == "__main__":
    raise SystemExit(main())
