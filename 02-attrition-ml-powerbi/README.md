# Case Study 02: Employee Attrition Modeling & Power BI Subgroup Audit

## Problem Statement

Leadership wanted to understand why employees were leaving and whether machine learning could reliably predict who would leave next. Using a merged 1,470-employee HR dataset (**403 leavers, 27.4% attrition rate**), I ran exploratory analysis, engineered features, trained and cross-validated two tree-ensemble classifiers (**Random Forest** and **AdaBoost**), and built a **Power BI executive dashboard** to inspect where the models actually work versus where they fail.

## Exploratory Finding: Senior Exits Dominate the Dataset

Before training a single model, EDA showed that attrition was heavily concentrated in two senior roles:
- **Managers:** 93 of 102 left (**91%**)
- **Research Directors:** 64 of 80 left (**80%**)
- **All other roles combined:** **19%** left

Outside those two senior roles, **overtime tripled attrition from 12% to 36%** and leavers earned lower monthly pay than stayers. Inside Managers and Research Directors, neither overtime nor pay explained the exits.

![Attrition rate by job role](./assets/attrition_by_job_role.png)

## Modeling Approach

- **Split & baseline:** 70/30 train/test split (1,029 training / 441 held-out test rows, `random_state=21`). Predicting that every employee stays yields **73.0% accuracy** (119 of 441 test employees left).
- **Feature engineering:** Added `high_income` (`MonthlyIncome >= 7000`) and `tenured` (`YearsAtCompany >= 11`), one-hot encoded `Gender`, `JobRole`, `Department`, and `MaritalStatus`, and kept the test set untouched during tuning.
- **Models:** Tuned `RandomForestClassifier(class_weight="balanced")` and `AdaBoostClassifier` via 3-fold `GridSearchCV` optimizing **F1** on the training split only, then exported scored train/test CSVs directly into Power BI.

## Held-Out Test Results & Power BI Subgroup Audit

Both models beat the 73% baseline on overall accuracy (**84% Random Forest**, **85% AdaBoost**), and train/test metrics stayed close (no severe overfitting). However, **accuracy alone hides a major operational blind spot** that only shows up when slicing precision and recall in Power BI:

| Test Subgroup (n) | Leavers | AdaBoost Precision / Recall | Random Forest Precision / Recall | Operational Takeaway |
|---|---:|---|---|---|
| **All test employees (441)** | 119 | **0.98** / 0.45 (53 caught) | 0.83 / **0.53** (63 caught) | AdaBoost gives a short, high-confidence list; Random Forest casts a wider net |
| **11+ years tenure (82)** | 32 | **1.00 / 0.91** (29 caught) | **1.00 / 0.94** (30 caught) | Highly reliable for long-tenured/senior exits |
| **Under 11 years tenure (359)** | 87 | 0.96 / 0.28 (24 caught) | 0.72 / 0.38 (33 caught) | Misses most early/mid-career leavers |
| **3 to 10 years tenure (273)** | 56 | **1.00 / 0.23** (13 caught) | 0.87 / **0.23** (13 caught) | **Primary blind spot:** misses 77% of mid-career exits |

### Power BI Dashboard Views

#### Overall Held-Out Test Set (n = 441)
![Power BI overall model precision and recall gauges](./assets/powerbi_overall_test.png)

#### Tenure Slice: 11+ Years (n = 82) vs. Under 11 Years (n = 359) vs. 3 to 10 Years (n = 273)

| 11+ Years Tenure | Under 11 Years Tenure | 3 to 10 Years Tenure |
|---|---|---|
| ![Power BI 11+ years](./assets/powerbi_tenured_11plus.png) | ![Power BI under 11 years](./assets/powerbi_under_11_years.png) | ![Power BI 3 to 10 years](./assets/powerbi_mid_career_3_to_10.png) |

## Executive Recommendations

1. **Audit the senior-role attrition first:** 157 of 182 Managers and Research Directors left. Verify data integrity first (confirming there is no coding or restructuring artifact), then run targeted exit interviews.
2. **Match the model to the intervention cost:** Use **AdaBoost** when HR wants a short, low-false-positive list (98% precision), and **Random Forest** when a broader screening list is acceptable (53% recall).
3. **Close the mid-career (3 to 10 year) blind spot:** Add missing signals such as manager feedback and structured exit-interview data, and test `OverTime` directly as a model feature (it showed a 3x attrition jump in EDA for non-senior staff but was excluded from the initial 19-column feature set).
4. **Act on overtime immediately outside senior roles:** Because overtime moved attrition from 12% to 36% across the broader workforce, workload review does not need to wait for a v2 model.

## Files & Usage

- [`train_attrition_models.py`](./train_attrition_models.py): End-to-end training, 3-fold F1 `GridSearchCV`, subgroup precision/recall audit, and Power BI CSV export.

```bash
pip install -r requirements.txt
python train_attrition_models.py --hr1 path/to/HRData1.csv --hr2 path/to/HRData2.csv --out-dir out
```
