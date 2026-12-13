#!/usr/bin/env python3
"""Employee Attrition Predictive Modeling & Tenure-Subgroup Audit.

Merges HR feature tables on EmployeeNumber, engineers income and tenure flags,
tunes Random Forest and AdaBoost classifiers using 3-fold CV on F1 (training set
only), audits performance across tenure subgroups (11+ years, under 11 years,
and 3-10 years), and exports Power BI-ready prediction CSVs.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd
from sklearn.ensemble import AdaBoostClassifier, RandomForestClassifier
from sklearn.metrics import classification_report, precision_score, recall_score
from sklearn.model_selection import GridSearchCV, train_test_split

MODEL_COLUMNS = [
    "Age",
    "Attrition",
    "Department",
    "Education",
    "Gender",
    "high_income",
    "JobRole",
    "JobSatisfaction",
    "MaritalStatus",
    "MonthlyIncome",
    "NumCompaniesWorked",
    "PerformanceRating",
    "StockOptionLevel",
    "tenured",
    "TotalWorkingYears",
    "TrainingTimesLastYear",
    "YearsAtCompany",
    "YearsInCurrentRole",
    "YearsWithCurrManager",
]

CATEGORICAL_COLUMNS = ["Gender", "JobRole", "Department", "MaritalStatus"]


def onehot_encode(df: pd.DataFrame, columns: list[str]) -> pd.DataFrame:
    """One-hot encode specified categorical columns and drop the originals."""
    dummies = pd.get_dummies(df[columns], dtype=int)
    return pd.concat([df.drop(columns=columns), dummies], axis=1)


def print_subgroup_audit(df: pd.DataFrame, label: str) -> None:
    """Print precision and recall for AdaBoost and Random Forest on a slice."""
    y_true = df["Attrition"]
    n_total = len(df)
    n_left = int(y_true.sum())
    rf_p = precision_score(y_true, df["RF_Attrition_Pred"], zero_division=0)
    rf_r = recall_score(y_true, df["RF_Attrition_Pred"], zero_division=0)
    ada_p = precision_score(y_true, df["ADA_Attrition_Pred"], zero_division=0)
    ada_r = recall_score(y_true, df["ADA_Attrition_Pred"], zero_division=0)
    print(
        f"{label:22s} | n={n_total:3d} (left={n_left:3d}) | "
        f"RF P={rf_p:.2f} R={rf_r:.2f} | ADA P={ada_p:.2f} R={ada_r:.2f}"
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Train and audit HR attrition models.")
    parser.add_argument("--hr1", type=Path, required=True, help="Path to HRData1.csv")
    parser.add_argument("--hr2", type=Path, required=True, help="Path to HRData2.csv")
    parser.add_argument("--out-dir", type=Path, default=Path("out"), help="Output folder for Power BI CSVs")
    parser.add_argument("--seed", type=int, default=21, help="Random seed for split and models")
    args = parser.parse_args()

    hr1 = pd.read_csv(args.hr1)
    hr2 = pd.read_csv(args.hr2)
    merged = pd.merge(hr1, hr2, on="EmployeeNumber", how="inner")

    if merged["Attrition"].dtype == object:
        merged["Attrition"] = merged["Attrition"].map({"Yes": 1, "No": 0}).astype(int)

    # Feature engineering
    merged["high_income"] = (merged["MonthlyIncome"] >= 7000).astype(int)
    merged["tenured"] = (merged["YearsAtCompany"] >= 11).astype(int)

    model_df = onehot_encode(merged[MODEL_COLUMNS].copy(), CATEGORICAL_COLUMNS)
    X = model_df.drop(columns=["Attrition"])
    y = model_df["Attrition"]

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.30, random_state=args.seed
    )
    baseline_acc = 1.0 - float(y_test.mean())
    print(f"Split: train={len(X_train)}, test={len(X_test)}, majority-class baseline={baseline_acc:.3f}")

    # Random Forest with 3-fold CV tuned on F1 (training set only)
    rf_grid = GridSearchCV(
        RandomForestClassifier(class_weight="balanced", random_state=args.seed),
        {"n_estimators": [100, 200], "max_depth": [5, 10, None], "min_samples_leaf": [1, 5]},
        cv=3,
        scoring="f1",
    )
    rf_grid.fit(X_train, y_train)
    rf_model = rf_grid.best_estimator_
    print("\nBest Random Forest params:", rf_grid.best_params_)
    print(classification_report(y_test, rf_model.predict(X_test)))

    # AdaBoost with 3-fold CV tuned on F1 (training set only)
    ada_grid = GridSearchCV(
        AdaBoostClassifier(random_state=args.seed),
        {"n_estimators": [50, 100, 200], "learning_rate": [0.01, 0.1, 1.0]},
        cv=3,
        scoring="f1",
    )
    ada_grid.fit(X_train, y_train)
    ada_model = ada_grid.best_estimator_
    print("Best AdaBoost params:", ada_grid.best_params_)
    print(classification_report(y_test, ada_model.predict(X_test)))

    # Export Power BI-ready prediction tables
    args.out_dir.mkdir(parents=True, exist_ok=True)
    for split_name, X_part, y_part in [("train", X_train, y_train), ("test", X_test, y_test)]:
        out_df = X_part.copy()
        out_df["Attrition"] = y_part
        out_df["RF_Attrition_Pred"] = rf_model.predict(X_part)
        out_df["ADA_Attrition_Pred"] = ada_model.predict(X_part)
        out_df.to_csv(args.out_dir / f"predictions_{split_name}.csv", index=False)

    # Subgroup audit on held-out test set
    test_scored = X_test.copy()
    test_scored["Attrition"] = y_test
    test_scored["RF_Attrition_Pred"] = rf_model.predict(X_test)
    test_scored["ADA_Attrition_Pred"] = ada_model.predict(X_test)

    print("\nSubgroup audit (held-out test set):")
    print_subgroup_audit(test_scored, "All test employees")
    print_subgroup_audit(test_scored[test_scored["YearsAtCompany"] >= 11], "11+ years tenure")
    print_subgroup_audit(test_scored[test_scored["YearsAtCompany"] < 11], "Under 11 years")
    print_subgroup_audit(
        test_scored[(test_scored["YearsAtCompany"] >= 3) & (test_scored["YearsAtCompany"] <= 10)],
        "3 to 10 years tenure",
    )


if __name__ == "__main__":
    main()
