"""Sprint 2 data splitting and preprocessing pipeline verification script.

Covers RET-012, RET-015, and RET-016:
- Splits raw data using stratified 70% train / 15% validation / 15% test (seed=42).
- Saves splits to data/processed/ without modifying data/Customer-Churn.csv.
- Fits the preprocessing pipeline ONLY on training data.
- Verifies transformed shapes, zero NaNs, unseen-category safety, and joblib reload.
"""

from pathlib import Path
import joblib
import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split

from src.preprocessing import (
    RANDOM_STATE,
    RAW_FEATURE_COLUMNS,
    build_preprocessing_pipeline,
)


RAW_DATA_PATH = Path("data/Customer-Churn.csv")
PROCESSED_DIR = Path("data/processed")
ARTIFACTS_DIR = Path("artifacts")


def create_stratified_splits(
    raw_path: Path = RAW_DATA_PATH,
    out_dir: Path = PROCESSED_DIR,
    random_state: int = RANDOM_STATE,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Perform 70/15/15 stratified split on raw dataset before any fitting."""
    df = pd.read_csv(raw_path)

    # Encode target cleanly to 0/1 while preserving raw feature columns
    df["target"] = (df["Churn"] == "Yes").astype(int)

    # First split: 70% train, 30% temp (val + test)
    train_df, temp_df = train_test_split(
        df,
        test_size=0.30,
        stratify=df["target"],
        random_state=random_state,
    )

    # Second split: split the 30% temp evenly into 15% validation and 15% held-out test
    val_df, test_df = train_test_split(
        temp_df,
        test_size=0.50,
        stratify=temp_df["target"],
        random_state=random_state,
    )

    out_dir.mkdir(parents=True, exist_ok=True)
    train_df.to_csv(out_dir / "train.csv", index=False)
    val_df.to_csv(out_dir / "val.csv", index=False)
    test_df.to_csv(out_dir / "test.csv", index=False)
    return train_df, val_df, test_df


def verify_sprint2_pipeline() -> None:
    """Create splits, fit preprocessing ONLY on X_train, and verify inference safety."""
    train_df, val_df, test_df = create_stratified_splits()

    print("=== RET-015: Stratified Train / Val / Test Split ===")
    for name, split in [("train", train_df), ("val", val_df), ("test", test_df)]:
        rate = split["target"].mean() * 100
        print(f"  {name:5s}: {len(split):4d} rows | churn_rate = {rate:.2f}%")

    X_train = train_df[RAW_FEATURE_COLUMNS]
    X_val = val_df[RAW_FEATURE_COLUMNS]
    X_test = test_df[RAW_FEATURE_COLUMNS]

    preprocessor = build_preprocessing_pipeline()
    X_train_t = preprocessor.fit_transform(X_train)
    X_val_t = preprocessor.transform(X_val)
    X_test_t = preprocessor.transform(X_test)

    feature_names = preprocessor.named_steps["column_transformer"].get_feature_names_out()
    print("\n=== RET-016: Fitted Preprocessing Pipeline ===")
    print("Transformed feature count:", len(feature_names))
    print("X_train shape:", X_train_t.shape, "| NaNs:", int(np.isnan(X_train_t).sum()))
    print("X_val   shape:", X_val_t.shape, "| NaNs:", int(np.isnan(X_val_t).sum()))
    print("X_test  shape:", X_test_t.shape, "| NaNs:", int(np.isnan(X_test_t).sum()))

    # Verify unseen category + blank TotalCharges + tenure==0 edge case
    unseen_record = X_val.iloc[[0]].copy()
    unseen_record["Contract"] = "Five year"  # unseen category
    unseen_record["tenure"] = 0
    unseen_record["TotalCharges"] = " "
    unseen_t = preprocessor.transform(unseen_record)
    print("Unseen-category + blank TotalCharges check shape:", unseen_t.shape, "| NaNs:", int(np.isnan(unseen_t).sum()))

    ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)
    prep_path = ARTIFACTS_DIR / "preprocessor.joblib"
    joblib.dump(preprocessor, prep_path)

    reloaded = joblib.load(prep_path)
    reloaded_t = reloaded.transform(X_val.iloc[:3])
    assert np.allclose(reloaded_t, X_val_t[:3]), "Reloaded preprocessor mismatch!"
    print(f"Saved & verified joblib round-trip at {prep_path}")


if __name__ == "__main__":
    verify_sprint2_pipeline()
