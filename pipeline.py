"""Validate Maven CSVs and build locally reproducible CRM reporting artifacts."""

from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

from reporting import publish

ROOT = Path(__file__).resolve().parent
SCHEMAS = {
    "accounts": "account sector year_established revenue employees office_location subsidiary_of",
    "products": "product series sales_price",
    "sales_teams": "sales_agent manager regional_office",
    "sales_pipeline": "opportunity_id sales_agent product account deal_stage engage_date close_date close_value",
    "data_dictionary": "Table Field Description",
}
DATES = {"engage_date", "close_date"}
NUMBERS = {"year_established", "revenue", "employees", "sales_price", "close_value"}
KEYS = {"accounts": "account", "products": "product", "sales_teams": "sales_agent",
        "sales_pipeline": "opportunity_id"}
STAGES = {"Won", "Lost", "Prospecting", "Engaging"}


def check(condition, message):
    if not condition:
        raise ValueError(message)


def load_sources(raw):
    frames = {}
    missing = [f"{table}.csv" for table in SCHEMAS if not (raw / f"{table}.csv").is_file()]
    check(not missing, f"Missing source files in {raw}: {', '.join(missing)}")
    for name, columns in SCHEMAS.items():
        frame = pd.read_csv(raw / f"{name}.csv", dtype="string")
        check(set(frame.columns) == set(columns.split()) and len(frame), f"Unexpected schema or empty table: {name}")
        for column in frame:
            values = frame[column].str.strip().replace("", pd.NA)
            if column in DATES:
                values = pd.to_datetime(values, format="%Y-%m-%d")
            if column in NUMBERS:
                values = pd.to_numeric(values)
                check(np.isfinite(values.dropna().to_numpy(dtype=float)).all(), f"Non-finite {name}.{column}")
            frame[column] = values
        if name in KEYS:
            key = frame[KEYS[name]]
            check(key.notna().all() and key.is_unique, f"Invalid primary key in {name}")
        frames[name] = frame

    events = frames["sales_pipeline"]
    aliases = int(events["product"].eq("GTXPro").sum())
    frames["accounts"]["sector"] = frames["accounts"]["sector"].replace("technolgy", "technology")
    events["product"] = events["product"].replace("GTXPro", "GTX Pro")
    for table in ("products", "sales_teams", "accounts"):
        key = KEYS[table]
        values = events[key].dropna() if key == "account" else events[key]
        check(values.isin(frames[table][key]).all(), f"Unmatched foreign key: {key}")

    check(events.deal_stage.notna().all() and set(events.deal_stage) == STAGES, "Unexpected stage values")
    closed = events.deal_stage.isin(["Won", "Lost"])
    won = events.deal_stage.eq("Won")
    lost = events.deal_stage.eq("Lost")
    check(events.close_date.notna().equals(closed), "Invalid close-date coverage")
    check(events.close_value.notna().equals(closed), "Invalid close-value coverage")
    check((events.engage_date.notna() == events.deal_stage.ne("Prospecting")).all(), "Invalid engagement-date coverage")
    check(events.loc[closed, "account"].notna().all(), "Missing closed-deal account")
    check(events.loc[closed, "close_date"].ge(events.loc[closed, "engage_date"]).all(), "Negative sales cycle")
    check(events.loc[won, "close_value"].gt(0).all() and events.loc[lost, "close_value"].eq(0).all(),
          "Unexpected closed-deal values")
    profile = pd.DataFrame(
        [{"table": name, "rows": len(frame), "column": col, "dtype": str(frame[col].dtype),
          "nulls": int(frame[col].isna().sum())} for name, frame in frames.items() for col in frame]
    )
    return frames, profile, aliases


def build():
    frames, profile, aliases = load_sources(ROOT / "data/raw")
    output = ROOT / "output"
    clean = ROOT / "data/clean"
    output.mkdir(exist_ok=True)
    clean.mkdir(exist_ok=True)
    events = frames["sales_pipeline"]
    with duckdb.connect(str(output / "crm.duckdb")) as db:
        db.begin()
        db.execute("DROP VIEW IF EXISTS opportunity_detail")
        for name, frame in frames.items():
            db.register("source_frame", frame)
            db.execute(f"CREATE OR REPLACE TABLE {name} AS SELECT * FROM source_frame")
            if name in KEYS:
                db.execute(f"ALTER TABLE {name} ADD PRIMARY KEY ({KEYS[name]})")
            db.unregister("source_frame")
        db.execute((ROOT / "sql/schema.sql").read_text())
        result = {}
        for file in sorted((ROOT / "sql").glob("[0-9]*.sql")):
            result[file.stem[3:]] = db.execute(file.read_text()).df()
        kpi = result["kpis"].iloc[0]
        raw_won = events.loc[events.deal_stage.eq("Won"), "close_value"]
        check(len(events) == kpi.opportunities, "Join changed opportunity grain")
        check(len(raw_won) == kpi.won and np.isclose(raw_won.sum(), kpi.won_revenue, rtol=0),
              "Independent pandas won reconciliation failed")
        for key in ("quarterly", "representatives", "regions", "products", "accounts", "manager"):
            check(np.isclose(result[key].won_revenue.sum(), kpi.won_revenue, rtol=0), f"{key} revenue does not reconcile")
        for name, frame in result.items():
            db.register("report_frame", frame)
            db.execute(f"CREATE OR REPLACE TABLE rpt_{name} AS SELECT * FROM report_frame")
            db.unregister("report_frame")
        detail = db.execute("SELECT * FROM opportunity_detail ORDER BY opportunity_id").df()
        db.commit()

    for name, frame in frames.items():
        frame.to_csv(clean / f"{name}.csv", index=False)
    profile.to_csv(output / "source_profile.csv", index=False)
    publish(output, ROOT / "docs", result, detail)
    print(f"Loaded {len(events):,} opportunities, normalized {aliases:,} product aliases, "
          f"and executed {len(result)} SQL queries. Won revenue: USD {kpi.won_revenue:,.0f}.")


if __name__ == "__main__":
    build()
