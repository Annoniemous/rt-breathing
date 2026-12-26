import pandas as pd
from pathlib import Path
import numpy as np

DATA_DIR = Path("data/raw")   # adjust if needed
TOL = 1e-6


def load_schedule(df: pd.DataFrame):
    """Extract and clean stimulus schedule."""
    df = df.copy()

    # Keep only actual stimulus trials
    df = df[df["side"].isin(["left", "right"])]

    # Keep only relevant columns
    df = df[["trial", "side", "scheduled_offset_s"]]

    # Drop rows with missing schedule info
    df = df.dropna(subset=["trial", "scheduled_offset_s"])

    # Ensure correct types
    df["trial"] = df["trial"].astype(int)

    return df.sort_values("trial").reset_index(drop=True)


def audit_against_reference(ref, test, name):
    report = {"participant": name}

    # --- Align on trial number ---
    merged = ref.merge(
        test,
        on="trial",
        how="inner",
        suffixes=("_ref", "_test"),
    )

    report["n_trials_compared"] = len(merged)
    report["missing_trials"] = len(ref) - len(merged)

    # --- Side mismatches ---
    report["side_mismatches"] = (
        merged["side_ref"] != merged["side_test"]
    ).sum()

    # --- Scheduled offset mismatches ---
    offset_diff = np.abs(
        merged["scheduled_offset_s_ref"]
        - merged["scheduled_offset_s_test"]
    )
    report["offset_mismatches"] = (offset_diff > TOL).sum()

    # --- ISI mismatches ---
    ref_isi = merged["scheduled_offset_s_ref"].diff()
    test_isi = merged["scheduled_offset_s_test"].diff()
    isi_diff = np.abs(ref_isi - test_isi)

    report["isi_mismatches"] = (isi_diff > TOL).sum()
    
    print(
        (merged["scheduled_offset_s_ref"]
        - merged["scheduled_offset_s_test"])
        .abs()
        .describe()
    )
    return report


def main():
    csvs = sorted(DATA_DIR.glob("*.csv"))
    if not csvs:
        raise RuntimeError("No CSV files found")

    # --- Reference participant ---
    ref_df = pd.read_csv(csvs[0])
    ref_schedule = load_schedule(ref_df)

    results = []

    for csv in csvs[1:]:
        df = pd.read_csv(csv)
        schedule = load_schedule(df)

        report = audit_against_reference(
            ref_schedule,
            schedule,
            csv.stem,
        )
        results.append(report)

    report_df = pd.DataFrame(results)

    print("\nTrack consistency report:\n")
    print(report_df.sort_values("participant"))

    report_df.to_csv(
        "track_consistency_report.csv",
        index=False,
    )





if __name__ == "__main__":
    main()

