# Data Analytics Portfolio

Two end-to-end data analytics case studies built in Python, SQL, scikit-learn, Matplotlib, and Power BI. Both focus on testing whether a headline metric hides an operational subgroup effect, validating outputs against source records, and stating the limits of the evidence plainly.

**Author:** Montana Stake ([montanars.com](https://montanars.com) | [LinkedIn](https://www.linkedin.com/in/montana-stake/) | [homelab-docs](https://github.com/montana-rs/homelab-docs) | [local-llm-docs](https://github.com/montana-rs/local-llm-docs))

---

## Featured Standalone Studies

| Project | Stack | Core Question & Finding |
|---|---|---|
| **[Virginia Data Center Load vs. Residential Electric Bills (2015-2027)](https://github.com/montana-rs/virginia-datacenter-grid-economics)** | DuckDB, SQL, Python (`pandas`, `statsmodels` HAC, `matplotlib`), `pytest`, GitHub Actions | Tested 141 months of EIA-861M state data, 11 years of finalized EIA-861 utility filings, FRED CPI/Henry Hub controls, and PJM BRA capacity auctions. Virginia's physical non-residential load surged **+39.9% through 2025 (+45.1% 2026 YTD)**, yet real residential rates stayed flat through 2025 (**NOVEC `-20.1%`**, **Dominion `+0.1%`**, low-DC **Appalachian Power `+24.2%`**; VA-vs-peer DiD `+0.001¢`, `p = 0.997`) before jumping after June 2025 alongside PJM neighbors (`MD +25.1%`, `PA +18.5%`, `VA +8.9%` vs. non-PJM `NC +1.6%`). |
| **[Coffee Inflation & Specialty Unit Economics (2000-2026)](https://github.com/montana-rs/coffee-inflation-unit-economics)** | DuckDB, SQL, Python (`pandas`, `statsmodels` HAC, block bootstrap, `matplotlib`), `pytest`, HTML/JS Simulator | Modeled 26 years of IMF Arabica/Robusta benchmarks against BLS retail ground roast (`APU0000717311`) and unbroken Coffee CPI (`CUSR0000SEFP01`). Pass-through peaks at months 4-6 (`$1.01/$1.00` green at 0-6 mo, `$1.35` at 0-12 mo vs. `$1.20` 16.5% roast-shrinkage physics), rockets-and-feathers is a 0-6 mo timing asymmetry (`p = 0.041` -> `p = 0.172` at 12 mo), official BLS coffee measures diverge by **29.2 pts** vs. 2011, and fixed-cost dilution means a +50% green shock requires **+22.2%** on mass-market cans vs. **+6.6%** on $18 specialty 12 oz bags. |
| **[Local AI Hardware vs. Cloud APIs: FinOps TCO Simulator](https://github.com/montana-rs/local-vs-cloud-tco-simulator)** ([Live Calculator](https://montana-rs.github.io/local-vs-cloud-tco-simulator/)) | Python (`numpy`, `scipy`, `matplotlib`), `pytest`, Zero-Backend HTML/JS Simulator, GitHub Actions | Modeled consumer/SMB GPU CapEx, idle-power tax, 80% queue saturation, nominal EIA electricity rates, symmetric Tier-1 `LinearSVC` cascade hosting/ops, and 5,000-trial Monte Carlo sensitivity anchored on measured `qwen4-log-triage-benchmark` throughput. **98.4% of SMB main-effect rank sensitivity** (Rank-OLS `R^2 = 87.6%`) comes from volume (`55.1%`), cloud API tier (`22.7%`), and engineer ops labor (`20.6%`), while electricity (`9.8c-32c/kWh`) contributes `<0.1%`. Homelab local wins **69.3%** of prior scenarios vs. **79.0% Cloud** under enterprise ops, and a 15% Tier-1 cascade cuts cloud bills **51%-83%** while expanding single-node local capacity **6.7x**. |

## Case Studies

| # | Project | Stack | Core Question & Finding |
|---|---|---|---|
| 01 | **[Miami Storm Events vs. Urban Property Crime (CY 2024)](./01-storm-crime-analysis/)** | SQL, Python (`pandas`, `scipy`, `matplotlib`) | Tested 315,310 Miami Police calls for service against 44 NOAA storm events. All storm days combined showed no significant shift (4.91% vs. 4.86%, p = 0.72), but **tropical-system days rose to 5.68% (p = 0.007)** and **burglary increased +18.7% (p = 0.038, not significant after Bonferroni adjustment)**. |
| 02 | **[Employee Attrition Modeling & Power BI Dashboard](./02-attrition-ml-powerbi/)** | Python (`pandas`, `scikit-learn`, `GridSearchCV`), Plotly, Power BI | Compared tuned Random Forest and AdaBoost classifiers against a 73% majority-class baseline (84% and 85% accuracy), then audited precision and recall in Power BI by tenure. Models caught **91% to 94% of leavers at 11+ years tenure (100% precision)** while catching only **23% in the 3 to 10 year mid-career band**. |

---

## Highlighted Visuals

### 1. Storm Events vs. Property Crime (315,310 Calls, CY 2024)
![Miami property crimes per day and percent change by incident type on storm days](./01-storm-crime-analysis/assets/storm_crime_daily_and_change.png)

### 2. Predictive Model Subgroup Audit (Power BI Dashboard)
Overall held-out test set (441 employees): AdaBoost reaches 0.98 precision / 0.45 recall; Random Forest reaches 0.83 precision / 0.53 recall. Slicing by tenure reveals where the models are reliable versus blind.

| Overall Test Set (n = 441) | 11+ Years Tenure (n = 82) | 3 to 10 Years Tenure (n = 273) |
|---|---|---|
| ![Overall Power BI gauges](./02-attrition-ml-powerbi/assets/powerbi_overall_test.png) | ![Tenured Power BI gauges](./02-attrition-ml-powerbi/assets/powerbi_tenured_11plus.png) | ![Mid-career Power BI gauges](./02-attrition-ml-powerbi/assets/powerbi_mid_career_3_to_10.png) |

---

## Practices Across Both Projects

- **Validate data before modeling:** Check date parsing, time zones, duplicate keys, and dictionary-to-data mismatches before running any statistical test or classifier.
- **Disaggregate headline averages:** In both case studies, the overall number missed the operational story until sliced by severity (tropical systems vs. ordinary storms) or subgroup (tenure and job role).
- **Avoid over-claiming:** Apply multiple-testing corrections (Bonferroni), hold out untouched test sets during hyperparameter search, and state clearly what the data cannot prove.
- **No credentials or raw third-party datasets committed:** Both pipelines accept local CSV or SQLite inputs via CLI arguments; no database passwords or proprietary data dumps are stored in this repository.
