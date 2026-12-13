# Case Study 01: Storm Events vs. Urban Property Crime (Miami, CY 2024)

## Problem Statement

Operational teams often hold strong intuition that property crime spikes during severe weather, but anecdotal memory favors unusual events. Across **315,310 calls for service** handled by the City of Miami Police Department in calendar year 2024, I tested whether property crimes actually made up a higher share of calls on storm days than on non-storm days, and which specific incident types shifted.

## Data Sources & Scope

- **NOAA Storm Events Database (2024):** Filtered from ~70,000 national records to **44 Miami-Dade County events** (`STATE = 'FLORIDA' AND CZ_NAME LIKE '%MIAMI%'`), all in `EST-5`. Expanding multi-day events across every calendar day touched yielded **32 storm days** and **6 tropical-system days** (tropical depression / tropical storm: Aug 3-4, Sep 26-27, Oct 9-10).
- **City of Miami Police Department Calls for Service (2024):** **315,310 records** (0 unparseable timestamps, 0 duplicate call numbers).
- **Property-crime definition:** Mapped directly by MPD signal code prefix (avoiding whitespace/dash mismatches) across FBI property-crime categories plus vandalism: burglary (`26`, `26O`, `26I`), larceny-theft (`27`, `27V`, `27R`), stolen vehicle (`22`), arson (`49`), and vandalism (`28`) = **15,340 property-crime calls**.

## Key Results

| Comparison | Property Share / Rate | Baseline | Test & p-value | Verdict |
|---|---|---|---|---|
| **All storm days (32)** vs. other days (334) | 4.91% of calls (1,320 / 26,875) | 4.86% of calls | Chi-square = 0.13, df = 1, p = 0.7217 | Not significant |
| **Tropical-system days (6)** vs. other days (360) | **5.68% of calls** | 4.85% of calls | **Chi-square = 7.19, df = 1, p = 0.0073** | **Significant (alpha = 0.05)** |
| Daily property crimes (all storm days) | 41.2 / day | 42.0 / day | Welch t = -0.52, p = 0.6071 | Not significant |
| Daily property crimes (tropical-system days) | 47.5 / day | 41.8 / day | Welch t = 1.91, p = 0.1128 | Suggestive only (n = 6 days) |
| Subtype: **Burglary (code 26)** on storm days | 3.94 / day (**+18.7%**) | 3.32 / day | Unadjusted p = 0.0379 | Flagged, **not significant after Bonferroni** (alpha = 0.0056) |
| Subtype: **Larceny theft (code 27)** on storm days | -9.2% vs. non-storm | Baseline | Exploratory | Lower on storm days |
| Subtype: **Vandalism (code 28)** on storm days | -6.0% vs. non-storm | Baseline | Exploratory | Slightly lower on storm days |

## Visualizations

### Property-Crime Share by Day Type
![Property-crime share of MPD calls by day type in 2024](./assets/storm_crime_share_by_day_type.png)

### Daily Time Series & Percent Change by Incident Type
![Daily property crimes and percent change by incident type on storm days](./assets/storm_crime_daily_and_change.png)

## Takeaways & Honest Limitations

1. **Ordinary storm days do not drive a general property-crime surge.** Treating all 32 storm days as one bucket masks the signal and produces no statistically significant difference in either share or daily count.
2. **Severe tropical systems show a measurable shift in call mix.** Across the 6 tropical-system days, property crimes rose to 5.68% of calls (p = 0.0073) and averaged 47.5 calls/day versus 41.8, though a 6-day sample in one calendar year is too small to build a reliable loss-prediction model on its own.
3. **Multiple-testing discipline matters.** Burglary rose +18.7% on storm days (unadjusted p = 0.038), which makes sense operationally when businesses or homes empty out, but once corrected across 9 simultaneous subtype tests (Bonferroni threshold p < 0.0056), no single subtype clears strict significance.
4. **Next-step data requirements:** Multi-year historical series (5+ hurricane seasons), storm-severity covariates (rainfall, wind speed, power outages), and ZIP/neighborhood-level spatial joins are needed before operational forecasting.

## Files & Usage

- [`queries.sql`](./queries.sql): SQL extraction and duplicate-check queries.
- [`analyze_storm_crime.py`](./analyze_storm_crime.py): Standalone Python pipeline supporting CSV or SQLite inputs.

```bash
pip install -r requirements.txt
python analyze_storm_crime.py --storm-csv path/to/stormevents2024.csv --crime-csv path/to/mpdcrimedata.csv --out-dir assets
```
