"""Structured EDA module for RetainAI (Sprint 1: RET-006 through RET-010).

Each function corresponds to a specific Sprint 1 ticket and avoids modifying
the raw dataset on disk.
"""

from pathlib import Path
import matplotlib
matplotlib.use("Agg")  # Non-interactive backend so plots save cleanly without GUI windows
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


DATA_PATH = Path("data/Customer-Churn.csv")
FIGURES_DIR = Path("reports/figures")


def load_raw_dataset(path: Path = DATA_PATH) -> pd.DataFrame:
    """Load the raw Telco Customer Churn CSV without modifying it."""
    if not path.exists():
        raise FileNotFoundError(f"Dataset not found at {path.resolve()}")
    return pd.read_csv(path)


def validate_structure(df: pd.DataFrame) -> None:
    """RET-006: Verify shape, dtypes, duplicates, unique IDs, and target values."""
    print("\n=== RET-006: Dataset Structure Validation ===")
    print("Shape (rows, cols):", df.shape)
    print("Exact duplicate rows:", int(df.duplicated().sum()))
    print("Unique customerIDs:", int(df["customerID"].nunique()))
    print("Duplicate customerIDs:", int(df["customerID"].duplicated().sum()))
    print("\nTarget (Churn) counts:\n", df["Churn"].value_counts(dropna=False))


def investigate_missing_values(df: pd.DataFrame) -> pd.Series:
    """RET-007: Quantify NaN + whitespace blanks and inspect TotalCharges blanks."""
    print("\n=== RET-007: Missing-Value Investigation ===")
    missing_nan = df.isna().sum()
    missing_blank = df.apply(lambda col: col.astype("string").str.strip().eq("").sum())
    summary = pd.DataFrame({
        "nan_count": missing_nan,
        "blank_count": missing_blank,
        "total_missing": missing_nan + missing_blank,
    })
    print(summary[summary["total_missing"] > 0])

    total_charges_num = pd.to_numeric(df["TotalCharges"], errors="coerce")
    print("NaNs created by pd.to_numeric(errors='coerce'):", int(total_charges_num.isna().sum()))

    blank_rows = df[total_charges_num.isna()]
    print("\n11 rows where TotalCharges is blank:")
    print(
        blank_rows[
            ["customerID", "tenure", "MonthlyCharges", "TotalCharges", "Contract", "Churn"]
        ].to_string()
    )
    print("Total rows in full dataset with tenure == 0:", int((df["tenure"] == 0).sum()))
    return total_charges_num


def run_statistical_analysis(df: pd.DataFrame, total_charges_num: pd.Series) -> None:
    """RET-008: Compute numeric summaries, IQR bounds, and categorical frequencies."""
    print("\n=== RET-008: Statistical Analysis ===")
    numeric_df = pd.DataFrame({
        "tenure": df["tenure"],
        "MonthlyCharges": df["MonthlyCharges"],
        "TotalCharges_num": total_charges_num,
    })
    stats = numeric_df.describe().T
    stats["median"] = numeric_df.median()
    stats["iqr"] = stats["75%"] - stats["25%"]
    stats["lower_iqr_fence"] = stats["25%"] - 1.5 * stats["iqr"]
    stats["upper_iqr_fence"] = stats["75%"] + 1.5 * stats["iqr"]
    print("Numeric Summary (including median and IQR outlier fences):")
    print(stats[["count", "mean", "median", "std", "min", "25%", "75%", "max", "lower_iqr_fence", "upper_iqr_fence"]].round(2).to_string())

    for col in ["tenure", "MonthlyCharges", "TotalCharges_num"]:
        s = numeric_df[col].dropna()
        q1, q3 = s.quantile(0.25), s.quantile(0.75)
        iqr = q3 - q1
        outliers = ((s < q1 - 1.5 * iqr) | (s > q3 + 1.5 * iqr)).sum()
        print(f"IQR outlier count for {col}: {int(outliers)}")

    print("\nBinary flag SeniorCitizen distribution (0=No, 1=Yes):")
    print(df["SeniorCitizen"].value_counts(normalize=False).to_dict())
    print((df["SeniorCitizen"].value_counts(normalize=True) * 100).round(2).to_dict())

    print("\nKey Categorical Frequencies (%):")
    for col in ["Contract", "InternetService", "PaymentMethod", "PaperlessBilling", "Partner", "Dependents"]:
        pct = (df[col].value_counts(normalize=True) * 100).round(2).to_dict()
        print(f"  {col}: {pct}")


def analyze_churn_distribution(df: pd.DataFrame) -> None:
    """RET-009: Measure class imbalance and churn rates across key business segments."""
    print("\n=== RET-009: Churn Distribution & Segment Analysis ===")
    counts = df["Churn"].value_counts()
    pcts = (df["Churn"].value_counts(normalize=True) * 100).round(2)
    print("Overall Churn Counts:", counts.to_dict())
    print("Overall Churn Percentages (%):", pcts.to_dict())

    df_seg = df.copy()
    df_seg["churn_flag"] = (df_seg["Churn"] == "Yes").astype(int)
    df_seg["tenure_bucket"] = pd.cut(
        df_seg["tenure"],
        bins=[-1, 12, 24, 48, 72],
        labels=["0-12m", "13-24m", "25-48m", "49-72m"],
    )

    for col in ["Contract", "tenure_bucket", "PaymentMethod", "InternetService", "SeniorCitizen", "TechSupport", "OnlineSecurity"]:
        seg = (
            df_seg.groupby(col, observed=False)["churn_flag"]
            .agg(customers="count", churn_rate=lambda s: round(s.mean() * 100, 2))
        )
        print(f"\nChurn Rate by {col}:\n{seg.to_string()}")


def generate_eda_plots(df: pd.DataFrame, total_charges_num: pd.Series, out_dir: Path = FIGURES_DIR) -> None:
    """RET-010: Save reproducible EDA visualizations to reports/figures/."""
    out_dir.mkdir(parents=True, exist_ok=True)
    df_plot = df.copy()
    df_plot["TotalCharges_num"] = total_charges_num
    df_plot["churn_flag"] = (df_plot["Churn"] == "Yes").astype(int)

    # 1. Target class distribution
    fig, ax = plt.subplots(figsize=(6, 4))
    counts = df_plot["Churn"].value_counts()
    bars = ax.bar(counts.index, counts.values, color=["#2E86AB", "#D64550"])
    ax.set_title("Churn Target Distribution (Class Imbalance)")
    ax.set_ylabel("Number of Customers")
    for bar, val in zip(bars, counts.values):
        pct = val / len(df_plot) * 100
        ax.text(bar.get_x() + bar.get_width() / 2, val + 60, f"{val} ({pct:.1f}%)", ha="center")
    ax.set_ylim(0, max(counts.values) * 1.15)
    fig.tight_layout()
    fig.savefig(out_dir / "01_churn_distribution.png", dpi=150, bbox_inches="tight")
    plt.close(fig)

    # 2. Numerical distributions by Churn
    fig, axes = plt.subplots(1, 3, figsize=(15, 4.5))
    num_cols = [("tenure", "Tenure (Months)"), ("MonthlyCharges", "Monthly Charges ($)"), ("TotalCharges_num", "Total Charges ($)")]
    for ax, (col, label) in zip(axes, num_cols):
        for status, color in [("No", "#2E86AB"), ("Yes", "#D64550")]:
            vals = df_plot.loc[df_plot["Churn"] == status, col].dropna()
            ax.hist(vals, bins=25, alpha=0.55, label=f"Churn={status}", color=color, density=True)
        ax.set_title(f"{label} by Churn")
        ax.set_xlabel(label)
        ax.set_ylabel("Density")
        ax.legend()
    fig.tight_layout()
    fig.savefig(out_dir / "02_numeric_distributions_by_churn.png", dpi=150, bbox_inches="tight")
    plt.close(fig)

    # 3. Churn rate across key categorical segments
    fig, axes = plt.subplots(1, 3, figsize=(16, 4.8))
    seg_cols = [("Contract", "Contract Type"), ("InternetService", "Internet Service"), ("PaymentMethod", "Payment Method")]
    for ax, (col, title) in zip(axes, seg_cols):
        rates = df_plot.groupby(col)["churn_flag"].mean().sort_values(ascending=False) * 100
        bars = ax.bar(range(len(rates)), rates.values, color="#E07A5F")
        ax.set_xticks(range(len(rates)))
        ax.set_xticklabels(rates.index, rotation=20, ha="right", fontsize=8.5)
        ax.set_ylabel("Churn Rate (%)")
        ax.set_title(f"Churn Rate by {title}")
        ax.set_ylim(0, max(rates.values) * 1.2)
        for bar, val in zip(bars, rates.values):
            ax.text(bar.get_x() + bar.get_width() / 2, val + 1, f"{val:.1f}%", ha="center", fontsize=8.5)
    fig.tight_layout()
    fig.savefig(out_dir / "03_churn_rate_by_segments.png", dpi=150, bbox_inches="tight")
    plt.close(fig)

    # 4. Correlation heatmap among numeric columns + churn_flag
    corr_df = df_plot[["SeniorCitizen", "tenure", "MonthlyCharges", "TotalCharges_num", "churn_flag"]].corr()
    print("\n=== RET-010: Pearson Correlation Matrix (Numeric + churn_flag) ===")
    print(corr_df.round(3).to_string())

    fig, ax = plt.subplots(figsize=(6.5, 5.5))
    im = ax.imshow(corr_df.values, cmap="coolwarm", vmin=-1, vmax=1)
    ax.set_xticks(range(len(corr_df.columns)))
    ax.set_yticks(range(len(corr_df.columns)))
    ax.set_xticklabels(corr_df.columns, rotation=30, ha="right")
    ax.set_yticklabels(corr_df.columns)
    for i in range(len(corr_df.columns)):
        for j in range(len(corr_df.columns)):
            ax.text(j, i, f"{corr_df.values[i, j]:.2f}", ha="center", va="center", color="black", fontsize=9)
    fig.colorbar(im, ax=ax, fraction=0.046, pad=0.04)
    ax.set_title("Numeric Correlation Matrix (Correlation != Causation)")
    fig.tight_layout()
    fig.savefig(out_dir / "04_numeric_correlation_heatmap.png", dpi=150, bbox_inches="tight")
    plt.close(fig)
    print(f"\nSaved 4 EDA plots to {out_dir.resolve()}")


def run_all_eda() -> None:
    """Execute complete Sprint 1 validation and EDA workflow."""
    df = load_raw_dataset()
    validate_structure(df)
    total_charges_num = investigate_missing_values(df)
    run_statistical_analysis(df, total_charges_num)
    analyze_churn_distribution(df)
    generate_eda_plots(df, total_charges_num)


if __name__ == "__main__":
    run_all_eda()
