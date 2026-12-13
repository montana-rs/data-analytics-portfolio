#!/usr/bin/env python3
"""Storm Events vs. Urban Property Crime Analysis (Miami, CY 2024).

Reads NOAA Storm Events (Miami-Dade) and City of Miami Police Department calls
for service from either local CSV exports or a SQLite database, cleans and
validates date alignment, runs hypothesis tests (chi-square, Welch t-test,
Bonferroni-adjusted subtype tests), and generates publication-ready charts.
"""

from __future__ import annotations

import argparse
import sqlite3
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
from scipy import stats

# FBI property-crime categories present in MPD signal codes plus vandalism.
# Matching on the signal code prefix prevents whitespace or dash drift from
# breaking classification.
PROPERTY_CODES: dict[str, str] = {
    "26": "Burglary",
    "26O": "Burglary - occupied",
    "26I": "Burglary - in progress",
    "27": "Larceny theft",
    "27V": "Larceny theft - motor vehicle",
    "27R": "Larceny theft - retail",
    "22": "Stolen vehicle",
    "49": "Arson",
    "28": "Vandalism",
}


def load_data(
    storm_csv: Path | None,
    crime_csv: Path | None,
    sqlite_db: Path | None,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Load storm events and calls-for-service records from SQLite or CSV."""
    if sqlite_db is not None:
        with sqlite3.connect(sqlite_db) as conn:
            storm = pd.read_sql_query(
                """
                SELECT EVENT_ID, EPISODE_ID, EVENT_TYPE, CZ_TYPE, CZ_NAME,
                       BEGIN_DATE_TIME, END_DATE_TIME, CZ_TIMEZONE, DAMAGE_PROPERTY
                FROM stormevents2024
                WHERE STATE = 'FLORIDA' AND CZ_NAME LIKE '%MIAMI%'
                """,
                conn,
            )
            crime = pd.read_sql_query(
                """
                SELECT CFSNumber, CFSDate, IncidentType, "ZIP Code", Neighborhood
                FROM mpdcrimedata
                """,
                conn,
            )
        return storm, crime

    if storm_csv is None or crime_csv is None:
        raise ValueError("Provide either --sqlite-db or both --storm-csv and --crime-csv.")

    storm = pd.read_csv(storm_csv, dtype=str)
    storm = storm[
        (storm["STATE"].str.upper() == "FLORIDA")
        & (storm["CZ_NAME"].str.upper().str.contains("MIAMI", na=False))
    ].copy()
    crime = pd.read_csv(crime_csv, dtype=str)
    return storm, crime


def prepare_datasets(
    storm: pd.DataFrame, crime: pd.DataFrame
) -> tuple[pd.DataFrame, pd.DataFrame, set[pd.Timestamp], set[pd.Timestamp]]:
    """Parse timestamps, expand multi-day storms, and flag property-crime calls."""
    storm = storm.copy()
    storm["begin"] = pd.to_datetime(storm["BEGIN_DATE_TIME"], format="%d-%b-%y %H:%M:%S")
    storm["end"] = pd.to_datetime(storm["END_DATE_TIME"], format="%d-%b-%y %H:%M:%S")
    storm["tropical"] = storm["EVENT_TYPE"].str.contains("Tropical", case=False, na=False)

    storm_days: set[pd.Timestamp] = set()
    tropical_days: set[pd.Timestamp] = set()
    for begin_day, end_day, is_tropical in zip(
        storm["begin"].dt.normalize(), storm["end"].dt.normalize(), storm["tropical"]
    ):
        days = pd.date_range(begin_day, end_day, freq="D")
        storm_days.update(days)
        if is_tropical:
            tropical_days.update(days)

    crime = crime.copy()
    crime["cfs_datetime"] = pd.to_datetime(crime["CFSDate"], errors="coerce")
    bad_dates = int(crime["cfs_datetime"].isna().sum())
    dup_calls = int(crime["CFSNumber"].duplicated().sum())
    print(f"Data audit | unparseable dates: {bad_dates} | duplicate CFSNumbers: {dup_calls}")

    crime = crime[crime["cfs_datetime"].notna()].drop_duplicates("CFSNumber").copy()
    crime["date"] = crime["cfs_datetime"].dt.normalize()
    crime["IncidentType"] = crime["IncidentType"].str.strip()
    crime["code"] = crime["IncidentType"].str.split("-", n=1).str[0].str.strip()
    crime["property_crime"] = crime["code"].isin(PROPERTY_CODES.keys())
    crime["storm_day"] = crime["date"].isin(storm_days)
    crime["tropical_day"] = crime["date"].isin(tropical_days)
    return storm, crime, storm_days, tropical_days


def run_hypothesis_tests(
    crime: pd.DataFrame,
    storm_days: set[pd.Timestamp],
    tropical_days: set[pd.Timestamp],
) -> tuple[pd.DataFrame, pd.DataFrame, dict[str, float]]:
    """Run chi-square share tests, Welch daily-rate tests, and Bonferroni subtype tests."""
    shares: dict[str, float] = {}
    for flag, label in [("storm_day", "All storm days"), ("tropical_day", "Tropical-system days")]:
        table = pd.crosstab(crime[flag], crime["property_crime"])
        chi2, p_val, dof, _ = stats.chi2_contingency(table)
        pct = (table[True] / table.sum(axis=1) * 100).round(2)
        shares[f"{flag}_true"] = float(pct[True])
        shares[f"{flag}_false"] = float(pct[False])
        print(
            f"{label}: {pct[True]:.2f}% vs {pct[False]:.2f}% | "
            f"chi2={chi2:.2f}, df={dof}, p={p_val:.4f}"
        )

    daily = crime.groupby("date").agg(
        calls=("property_crime", "size"),
        property_crimes=("property_crime", "sum"),
    )
    daily["property_share"] = daily["property_crimes"] / daily["calls"] * 100
    daily["storm_day"] = daily.index.isin(storm_days)
    daily["tropical_day"] = daily.index.isin(tropical_days)

    for col, label in [("storm_day", "storm days"), ("tropical_day", "tropical-system days")]:
        res = stats.ttest_ind(
            daily.loc[daily[col], "property_crimes"],
            daily.loc[~daily[col], "property_crimes"],
            equal_var=False,
        )
        print(
            f"Daily property crimes ({label}): "
            f"{daily.loc[daily[col], 'property_crimes'].mean():.2f} vs "
            f"{daily.loc[~daily[col], 'property_crimes'].mean():.2f} | "
            f"Welch t={res.statistic:.2f}, p={res.pvalue:.4f}"
        )

    n_storm = len(storm_days)
    n_other = daily.shape[0] - n_storm
    bonferroni_alpha = 0.05 / len(PROPERTY_CODES)
    rows = []
    for code, label in PROPERTY_CODES.items():
        is_type = crime["code"] == code
        table = pd.crosstab(crime["storm_day"], is_type)
        p_val = float(stats.chi2_contingency(table)[1])
        storm_rate = float((is_type & crime["storm_day"]).sum()) / n_storm
        other_rate = float((is_type & ~crime["storm_day"]).sum()) / n_other
        pct_change = (storm_rate / other_rate - 1.0) * 100.0 if other_rate else 0.0
        rows.append(
            {
                "incident_type": label,
                "storm_day_count": int((is_type & crime["storm_day"]).sum()),
                "per_storm_day": round(storm_rate, 2),
                "per_other_day": round(other_rate, 2),
                "pct_change": round(pct_change, 1),
                "p_value": round(p_val, 4),
                "significant_bonferroni": p_val < bonferroni_alpha,
            }
        )
    by_type = pd.DataFrame(rows).sort_values("pct_change", ascending=False)
    print("\nSubtype breakdown (Bonferroni threshold =", round(bonferroni_alpha, 4), "):")
    print(by_type.to_string(index=False))
    return daily, by_type, shares


def save_charts(
    daily: pd.DataFrame,
    by_type: pd.DataFrame,
    shares: dict[str, float],
    out_dir: Path,
) -> None:
    """Export both portfolio figures."""
    out_dir.mkdir(parents=True, exist_ok=True)

    # Chart 1: Property-crime share of all calls by day type
    fig1, ax = plt.subplots(figsize=(8, 4.5))
    labels = [
        f"Non-storm days ({int((~daily['storm_day']).sum())})",
        f"All storm days ({int(daily['storm_day'].sum())})",
        f"Tropical-system days ({int(daily['tropical_day'].sum())})",
    ]
    vals = [shares["storm_day_false"], shares["storm_day_true"], shares["tropical_day_true"]]
    bars = ax.bar(labels, vals, color=["#9e9e9e", "#1f77b4", "#d62728"])
    for bar, val in zip(bars, vals):
        ax.text(bar.get_x() + bar.get_width() / 2, val + 0.05, f"{val:.2f}%", ha="center", fontsize=10)
    ax.set_ylim(0, 7)
    ax.set_ylabel("Property crimes as % of all calls")
    ax.set_title("Property-Crime Share of MPD Calls by Day Type, 2024")
    ax.spines[["top", "right"]].set_visible(False)
    fig1.tight_layout()
    fig1.savefig(out_dir / "storm_crime_share_by_day_type.png", dpi=150, bbox_inches="tight")
    plt.close(fig1)

    # Chart 2: Daily time series + subtype % change
    fig2, (ax1, ax2) = plt.subplots(1, 2, figsize=(15, 5), gridspec_kw={"width_ratios": [1.6, 1]})
    ax1.plot(daily.index, daily["property_crimes"].rolling(7, center=True).mean(), color="gray", label="7-day average")
    ax1.scatter(daily.index[daily["storm_day"]], daily.loc[daily["storm_day"], "property_crimes"], color="#1f77b4", s=20, label="Storm day")
    ax1.scatter(daily.index[daily["tropical_day"]], daily.loc[daily["tropical_day"], "property_crimes"], color="#d62728", s=40, label="Tropical-system day")
    ax1.axvspan(pd.Timestamp("2024-06-01"), pd.Timestamp("2024-11-30"), color="#fdd49e", alpha=0.3, label="Hurricane season")
    ax1.set_title("Property Crimes per Day, 2024")
    ax1.set_ylabel("Property crimes")
    ax1.legend(loc="upper left", fontsize=8)

    bt = by_type.sort_values("pct_change")
    colors = [
        "#d62728" if sig else ("#1f77b4" if val > 0 else "#9e9e9e")
        for sig, val in zip(bt["p_value"] < 0.05, bt["pct_change"])
    ]
    ax2.barh(bt["incident_type"], bt["pct_change"], color=colors)
    ax2.axvline(0, color="black", linewidth=0.8)
    ax2.set_title("Change in Daily Rate on Storm Days (red: p < 0.05)")
    ax2.set_xlabel("% change vs. non-storm days")

    for axis in (ax1, ax2):
        axis.spines[["top", "right"]].set_visible(False)
    fig2.text(
        0.99,
        0.01,
        "Source: MPD calls for service and NOAA Storm Events, 2024 | Montana Stake",
        ha="right",
        fontsize=8,
        color="gray",
    )
    fig2.tight_layout()
    fig2.savefig(out_dir / "storm_crime_daily_and_change.png", dpi=150, bbox_inches="tight")
    plt.close(fig2)


def main() -> None:
    parser = argparse.ArgumentParser(description="Analyze Miami storm events vs. property-crime calls.")
    parser.add_argument("--storm-csv", type=Path, help="Path to NOAA 2024 storm events CSV")
    parser.add_argument("--crime-csv", type=Path, help="Path to MPD 2024 calls for service CSV")
    parser.add_argument("--sqlite-db", type=Path, help="Optional SQLite DB containing both tables")
    parser.add_argument("--out-dir", type=Path, default=Path("assets"), help="Output directory for charts")
    args = parser.parse_args()

    storm_raw, crime_raw = load_data(args.storm_csv, args.crime_csv, args.sqlite_db)
    _, crime, storm_days, tropical_days = prepare_datasets(storm_raw, crime_raw)
    daily, by_type, shares = run_hypothesis_tests(crime, storm_days, tropical_days)
    save_charts(daily, by_type, shares, args.out_dir)


if __name__ == "__main__":
    main()
