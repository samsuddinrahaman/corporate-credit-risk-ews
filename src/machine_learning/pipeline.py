"""Model B: Predictive 12-Month Simulated Default Risk Pipeline.

Trains and compares Logistic Regression, Random Forest, and Gradient Boosting
with borrower-disjoint splits, class imbalance handling, calibration evaluation,
feature importance, and diagnostic plots.
"""

import json
from pathlib import Path
from typing import Any

import joblib
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.calibration import calibration_curve
from sklearn.ensemble import GradientBoostingClassifier, RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    average_precision_score,
    brier_score_loss,
    confusion_matrix,
    f1_score,
    precision_recall_curve,
    precision_score,
    recall_score,
    roc_auc_score,
    roc_curve,
)
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from src.config import BASE_DIR

FEATURE_COLUMNS = [
    "debt_to_equity",
    "current_ratio",
    "quick_ratio",
    "interest_coverage_ratio",
    "dscr",
    "ebitda_margin",
    "net_profit_margin",
    "revenue_growth_yoy",
    "operating_cash_flow_ratio",
    "ltv_ratio",
    "credit_utilisation_ratio",
    "max_dpd",
    "avg_utilisation_pct",
    "industry_stress_score",
    "covenant_breach_flag",
    "delayed_reporting_flag",
    "high_severity_nfr_count",
]


def build_feature_table(datasets: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Build a borrower-level feature matrix using latest available monitoring snapshot (no future leakage)."""
    b = datasets["borrowers"][["borrower_id", "industry_id", "simulated_default_12m"]].copy()
    ind = datasets["industries"][["industry_id", "industry_stress_score"]]
    b = b.merge(ind, on="industry_id", how="left")

    # Latest quarter ratios
    ratios = datasets["financial_ratios"].sort_values("period_end_date").groupby("borrower_id").last().reset_index()
    stmts = datasets["financial_statements"].sort_values("period_end_date").groupby("borrower_id").last().reset_index()

    fac_agg = (
        datasets["lending_facilities"]
        .groupby("borrower_id")
        .agg(
            max_dpd=("days_past_due", "max"),
            avg_utilisation_pct=("credit_utilisation_pct", "mean"),
            covenant_breach_flag=("covenant_status", lambda s: int((s == "Breached").any())),
        )
        .reset_index()
    )

    nfr = datasets["non_financial_risk_events"]
    if len(nfr) > 0:
        nfr_agg = (
            nfr[nfr["severity"].isin(["High", "Critical"])]
            .groupby("borrower_id")
            .size()
            .rename("high_severity_nfr_count")
            .reset_index()
        )
    else:
        nfr_agg = pd.DataFrame(columns=["borrower_id", "high_severity_nfr_count"])

    df = (
        b.merge(ratios, on="borrower_id", how="left")
        .merge(stmts[["borrower_id", "delayed_reporting_flag"]], on="borrower_id", how="left")
        .merge(fac_agg, on="borrower_id", how="left")
        .merge(nfr_agg, on="borrower_id", how="left")
    )
    df["delayed_reporting_flag"] = df["delayed_reporting_flag"].fillna(False).astype(int)
    df["high_severity_nfr_count"] = df["high_severity_nfr_count"].fillna(0).astype(int)
    df["covenant_breach_flag"] = df["covenant_breach_flag"].fillna(0).astype(int)
    return df


def train_and_evaluate_models(
    datasets: dict[str, pd.DataFrame],
    random_seed: int = 42,
    save_artifacts: bool = True,
) -> dict[str, Any]:
    """Train Logistic Regression, Random Forest, and Gradient Boosting, and evaluate on holdout test set."""
    df = build_feature_table(datasets)
    X = df[FEATURE_COLUMNS].copy()
    y = df["simulated_default_12m"].astype(int).values

    # Borrower-disjoint Train (60%) / Validation (20%) / Test (20%) split
    X_train_val, X_test, y_train_val, y_test = train_test_split(
        X, y, test_size=0.20, stratify=y, random_state=random_seed
    )
    X_train, X_val, y_train, y_val = train_test_split(
        X_train_val, y_train_val, test_size=0.25, stratify=y_train_val, random_state=random_seed
    )

    candidates = {
        "LogisticRegression": Pipeline(
            [
                ("imputer", SimpleImputer(strategy="median")),
                ("scaler", StandardScaler()),
                ("clf", LogisticRegression(max_iter=1000, class_weight="balanced", random_state=random_seed)),
            ]
        ),
        "RandomForest": Pipeline(
            [
                ("imputer", SimpleImputer(strategy="median")),
                ("clf", RandomForestClassifier(n_estimators=150, max_depth=8, class_weight="balanced_subsample", random_state=random_seed, n_jobs=-1)),
            ]
        ),
        "GradientBoosting": Pipeline(
            [
                ("imputer", SimpleImputer(strategy="median")),
                ("clf", GradientBoostingClassifier(n_estimators=120, max_depth=3, learning_rate=0.06, random_state=random_seed)),
            ]
        ),
    }

    results: dict[str, Any] = {}
    fitted_models: dict[str, Pipeline] = {}

    for name, pipe in candidates.items():
        pipe.fit(X_train, y_train)
        probs = pipe.predict_proba(X_test)[:, 1]
        preds = (probs >= 0.50).astype(int)
        cm = confusion_matrix(y_test, preds).tolist()
        results[name] = {
            "roc_auc": round(float(roc_auc_score(y_test, probs)), 4),
            "pr_auc": round(float(average_precision_score(y_test, probs)), 4),
            "precision": round(float(precision_score(y_test, preds, zero_division=0)), 4),
            "recall": round(float(recall_score(y_test, preds, zero_division=0)), 4),
            "f1_score": round(float(f1_score(y_test, preds, zero_division=0)), 4),
            "brier_score": round(float(brier_score_loss(y_test, probs)), 4),
            "confusion_matrix": cm,
        }
        fitted_models[name] = pipe

    # Select champion balancing ROC-AUC and Brier calibration
    champion_name = max(results.keys(), key=lambda k: results[k]["roc_auc"] - 0.15 * results[k]["brier_score"])
    champion_pipe = fitted_models[champion_name]

    # Extract feature importances / coefficients
    clf = champion_pipe.named_steps["clf"]
    if hasattr(clf, "feature_importances_"):
        importances = clf.feature_importances_
    else:
        importances = np.abs(clf.coef_[0])
    feat_imp = sorted(
        [{"feature": f, "importance": round(float(imp), 4)} for f, imp in zip(FEATURE_COLUMNS, importances)],
        key=lambda x: x["importance"],
        reverse=True,
    )

    summary = {
        "champion_model": champion_name,
        "dataset_size": len(df),
        "default_rate": round(float(y.mean()), 4),
        "split_sizes": {"train": len(X_train), "validation": len(X_val), "test": len(X_test)},
        "models": results,
        "feature_importance": feat_imp,
        "disclaimer": "Evaluated on synthetic banking data; does not establish real-world predictive validity.",
    }

    if save_artifacts:
        eval_dir = BASE_DIR / "models" / "evaluation"
        eval_dir.mkdir(parents=True, exist_ok=True)
        joblib.dump(champion_pipe, BASE_DIR / "models" / "champion_model.joblib")
        with (eval_dir / "model_metrics.json").open("w", encoding="utf-8") as f:
            json.dump(summary, f, indent=2)
        _save_diagnostic_plots(fitted_models, X_test, y_test, feat_imp, eval_dir)

    return {
        "summary": summary,
        "champion_pipeline": champion_pipe,
        "feature_df": df,
    }


def _save_diagnostic_plots(
    fitted_models: dict[str, Pipeline],
    X_test: pd.DataFrame,
    y_test: np.ndarray,
    feat_imp: list[dict[str, Any]],
    eval_dir: Path,
) -> None:
    """Save ROC, PR, Calibration, and Feature Importance PNG charts."""
    # 1. ROC & PR Curve
    fig, axes = plt.subplots(1, 2, figsize=(12, 5))
    for name, pipe in fitted_models.items():
        probs = pipe.predict_proba(X_test)[:, 1]
        fpr, tpr, _ = roc_curve(y_test, probs)
        prec, rec, _ = precision_recall_curve(y_test, probs)
        axes[0].plot(fpr, tpr, label=f"{name} (AUC={roc_auc_score(y_test, probs):.3f})")
        axes[1].plot(rec, prec, label=f"{name} (PR={average_precision_score(y_test, probs):.3f})")
    axes[0].plot([0, 1], [0, 1], "k--", alpha=0.5)
    axes[0].set_title("ROC Curve Comparison")
    axes[0].set_xlabel("False Positive Rate")
    axes[0].set_ylabel("True Positive Rate")
    axes[0].legend()

    axes[1].set_title("Precision-Recall Curve")
    axes[1].set_xlabel("Recall")
    axes[1].set_ylabel("Precision")
    axes[1].legend()
    plt.tight_layout()
    plt.savefig(eval_dir / "roc_pr_curves.png", dpi=150)
    plt.close(fig)

    # 2. Calibration Curve
    fig, ax = plt.subplots(figsize=(6, 5))
    for name, pipe in fitted_models.items():
        probs = pipe.predict_proba(X_test)[:, 1]
        frac_pos, mean_pred = calibration_curve(y_test, probs, n_bins=8, strategy="quantile")
        ax.plot(mean_pred, frac_pos, marker="o", label=name)
    ax.plot([0, 1], [0, 1], "k--", label="Perfectly Calibrated")
    ax.set_title("Probability Calibration Curve")
    ax.set_xlabel("Mean Predicted Probability")
    ax.set_ylabel("Fraction of Positives")
    ax.legend()
    plt.tight_layout()
    plt.savefig(eval_dir / "calibration_curve.png", dpi=150)
    plt.close(fig)

    # 3. Top 10 Feature Importance
    top10 = feat_imp[:10][::-1]
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.barh([x["feature"] for x in top10], [x["importance"] for x in top10], color="#1E3A8A")
    ax.set_title("Top 10 Predictive Features (Champion Model)")
    ax.set_xlabel("Importance / Absolute Coefficient")
    plt.tight_layout()
    plt.savefig(eval_dir / "feature_importance.png", dpi=150)
    plt.close(fig)
