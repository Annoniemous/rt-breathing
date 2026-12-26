import pandas as pd
from pathlib import Path

# ===== CONFIG =====
DATA_DIR = Path("data/raw/")  # <-- change this
TIMESTAMP_COLS = [
    "actual_onset_timestamp_utc",
    "response_timestamp_utc",
]
RT_COL = "RT_seconds"
# ==================


def reconstruct_rt(df: pd.DataFrame) -> pd.DataFrame:
    """
    Overwrite RT_seconds using:
    response_timestamp_utc - actual_onset_timestamp_utc
    """

    # Parse timestamps safely
    for col in TIMESTAMP_COLS:
        df[col] = pd.to_datetime(df[col], errors="coerce", utc=True)

    # Compute RT in seconds
    rt_reconstructed = (
        df["response_timestamp_utc"] - df["actual_onset_timestamp_utc"]
    ).dt.total_seconds()

    # Overwrite RT only where both timestamps exist
    mask_valid = rt_reconstructed.notna()
    df.loc[mask_valid, RT_COL] = rt_reconstructed.loc[mask_valid]

    return df


def batch_process(directory: Path):
    csv_files = sorted(directory.glob("*.csv"))

    if not csv_files:
        raise RuntimeError(f"No CSV files found in {directory}")

    print(f"Found {len(csv_files)} CSV files\n")

    for csv_path in csv_files:
        df = pd.read_csv(csv_path)

        if RT_COL not in df.columns:
            print(f"[SKIP] {csv_path.name} — no RT column")
            continue

        rt_before = df[RT_COL].copy()

        df = reconstruct_rt(df)

        # Diagnostics
        n_changed = (
            (rt_before.notna())
            & (df[RT_COL].notna())
            & (abs(rt_before - df[RT_COL]) > 1e-6)
        ).sum()

        df.to_csv(csv_path, index=False)
        print(f"[FIXED] {csv_path.name} — RTs updated: {n_changed}")


if __name__ == "__main__":
    batch_process(DATA_DIR)
